from concurrent.futures import ThreadPoolExecutor
from queue import Queue
from uuid import UUID, uuid4

from sqlalchemy import delete, text

from app.db.session import SessionLocal
from app.models import User, UserSession
from app.services.session_service import (
    authenticate_session,
    create_session,
    revoke_session,
)
from scripts.smoke_invitation_concurrency import (
    configure_transaction,
    wait_for_lock,
)


def run_transaction_b(
    token: str,
    *,
    revoke: bool,
    pid_queue: Queue[int],
) -> UUID | bool | None:
    with SessionLocal.begin() as db:
        configure_transaction(db)

        pid = db.scalar(text("SELECT pg_backend_pid()"))
        assert pid is not None

        pid_queue.put(pid)

        if revoke:
            return revoke_session(db, token)

        return authenticate_session(db, token)


def run_case(
    *,
    revoke_first: bool,
    commit_first: bool,
) -> None:
    user_id = uuid4()

    try:
        with SessionLocal.begin() as db:
            user = User(
                id=user_id,
                display_name="Session Concurrency Test",
            )

            db.add(user)
            db.flush()

            issued = create_session(db, user_id)

        pid_queue: Queue[int] = Queue()

        with ThreadPoolExecutor(max_workers=1) as executor:
            with SessionLocal() as db_a:
                configure_transaction(db_a)

                if revoke_first:
                    assert revoke_session(db_a, issued.token) is True

                    print("PASS: Transaction A revoked session")

                else:
                    assert authenticate_session(db_a, issued.token) == user_id

                    print("PASS: Transaction A authenticated")

                pid_a = db_a.scalar(text("SELECT pg_backend_pid()"))
                assert pid_a is not None

                future = executor.submit(
                    run_transaction_b,
                    issued.token,
                    revoke=not revoke_first,
                    pid_queue=pid_queue,
                )

                try:
                    pid_b = pid_queue.get(timeout=10)

                    assert pid_a != pid_b

                    wait_for_lock(db_a, pid_a, pid_b)

                    print("PASS: Transaction B is blocked")

                    if commit_first:
                        db_a.commit()
                        print("Transaction A: COMMIT")
                    else:
                        db_a.rollback()
                        print("Transaction A: ROLLBACK")

                finally:
                    db_a.rollback()

            result_b = future.result(timeout=20)

        with SessionLocal() as db:
            session = db.get(
                UserSession,
                issued.session_id,
            )

            assert session is not None
            assert session.expires_at == issued.expires_at

            if revoke_first and commit_first:
                assert result_b is None
                assert session.revoked_at is not None

                print("PASS: Authentication rejected")

            elif not revoke_first:
                assert result_b is True
                assert session.revoked_at is not None

                print("PASS: Session revoked")

            else:
                assert result_b == user_id
                assert session.revoked_at is None

                print("PASS: Authentication succeeded after rollback")

            expected_user = user_id if revoke_first and not commit_first else None

            assert authenticate_session(db, issued.token) == expected_user

            print("PASS: Final authentication state")
            print("PASS: Absolute expiry preserved")

    finally:
        with SessionLocal.begin() as db:
            db.execute(delete(User).where(User.id == user_id))

        print("CLEANUP: Test records removed")


def main() -> None:
    print("\n=== CASE A: REVOKE FIRST ===")
    run_case(
        revoke_first=True,
        commit_first=True,
    )

    print("\n=== CASE B: AUTHENTICATE FIRST ===")
    run_case(
        revoke_first=False,
        commit_first=True,
    )

    print("\n=== CASE C: REVOKE ROLLBACK ===")
    run_case(
        revoke_first=True,
        commit_first=False,
    )

    print("\nALL SESSION CONCURRENCY TESTS PASSED")


if __name__ == "__main__":
    main()
