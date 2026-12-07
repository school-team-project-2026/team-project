from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
from datetime import timedelta
from queue import Queue
from threading import Event
from unittest.mock import patch
from uuid import UUID

from sqlalchemy import delete, select, text

from app.core.tokens import generate_token
from app.db.session import SessionLocal
from app.models import OIDCFlow
from app.services import oidc_flow_service as service
from scripts.smoke_invitation_concurrency import (
    configure_transaction,
    wait_for_lock,
)


def consume_as_transaction_b(
    state: str,
    browser_token: str,
    pid_queue: Queue[int],
) -> service.ConsumedOIDCFlow | None:
    try:
        with SessionLocal.begin() as db:
            configure_transaction(db)

            pid = db.scalar(text("SELECT pg_backend_pid()"))
            assert pid is not None

            pid_queue.put(pid)

            return service.consume_oidc_flow(
                db,
                state,
                browser_token,
            )

    except service.OIDCFlowUnavailableError:
        return None


def cleanup_flow(flow_id: UUID) -> None:
    with SessionLocal.begin() as db:
        configure_transaction(db)

        db.execute(delete(OIDCFlow).where(OIDCFlow.id == flow_id))

    print("CLEANUP: Test records removed")


def run_case(mode: str) -> None:
    browser_token = generate_token()
    flow_id: UUID | None = None

    try:
        with SessionLocal.begin() as db:
            configure_transaction(db)

            issued = service.create_oidc_flow(
                db,
                browser_token,
            )

            flow_id = issued.flow_id

        pid_queue: Queue[int] = Queue()
        deadline_reached = Event()

        before_expiry = issued.expires_at - timedelta(minutes=1)

        def controlled_clock():
            if deadline_reached.is_set():
                return issued.expires_at

            return before_expiry

        clock_context = (
            patch.object(
                service,
                "_utc_now",
                side_effect=controlled_clock,
            )
            if mode == "expiry"
            else nullcontext()
        )

        with (
            clock_context,
            ThreadPoolExecutor(max_workers=1) as executor,
        ):
            with SessionLocal() as db_a:
                configure_transaction(db_a)

                if mode == "expiry":
                    locked_id = db_a.scalar(
                        select(OIDCFlow.id)
                        .where(OIDCFlow.id == flow_id)
                        .with_for_update()
                    )

                    assert locked_id == flow_id

                    print("Transaction A: Flow locked")

                else:
                    consumed_a = service.consume_oidc_flow(
                        db_a,
                        issued.state,
                        browser_token,
                    )

                    assert consumed_a.nonce == issued.nonce

                    print("Transaction A: Flow consumed")

                pid_a = db_a.scalar(text("SELECT pg_backend_pid()"))
                assert pid_a is not None

                future = executor.submit(
                    consume_as_transaction_b,
                    issued.state,
                    browser_token,
                    pid_queue,
                )

                try:
                    pid_b = pid_queue.get(timeout=10)

                    assert pid_a != pid_b

                    wait_for_lock(db_a, pid_a, pid_b)

                    print("PASS: Transaction B is blocked")

                    if mode == "expiry":
                        deadline_reached.set()

                        print("Clock: Expiry boundary reached")

                    if mode == "rollback":
                        db_a.rollback()
                        print("Transaction A: ROLLBACK")

                    else:
                        db_a.commit()
                        print("Transaction A: COMMIT")

                finally:
                    db_a.rollback()

            result_b = future.result(timeout=20)

        with SessionLocal() as db:
            configure_transaction(db)

            remaining = db.get(OIDCFlow, flow_id)

            if mode == "commit":
                assert result_b is None
                assert remaining is None

                print("PASS: Duplicate consumption rejected")

            elif mode == "rollback":
                assert result_b is not None

                assert result_b.nonce == issued.nonce

                assert result_b.code_verifier == issued.code_verifier

                assert remaining is None

                print("PASS: Consumption succeeded after rollback")

            else:
                assert result_b is None
                assert remaining is not None

                print("PASS: Expired flow rejected")
                print("PASS: Expired flow retained for cleanup")

    finally:
        if flow_id is not None:
            cleanup_flow(flow_id)


def main() -> None:
    print("\n=== CASE A: CONSUMPTION COMMIT ===")
    run_case("commit")

    print("\n=== CASE B: CONSUMPTION ROLLBACK ===")
    run_case("rollback")

    print("\n=== CASE C: EXPIRY WHILE WAITING ===")
    run_case("expiry")

    print("\nALL OIDC FLOW CONCURRENCY TESTS PASSED")


if __name__ == "__main__":
    main()
