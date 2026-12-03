from concurrent.futures import ThreadPoolExecutor
from queue import Queue
from uuid import UUID, uuid4

from sqlalchemy import delete, func, select, text, update

from app.db.session import SessionLocal
from app.models import User, UserSession
from app.services.session_service import (
    SessionUnavailableError,
    authenticate_session,
    create_session,
)
from scripts.smoke_invitation_concurrency import (
    configure_transaction,
    wait_for_lock,
)


def setup_user(user_id: UUID) -> None:
    with SessionLocal.begin() as db:
        configure_transaction(db)

        db.add(
            User(
                id=user_id,
                display_name="Session Issuance Smoke Test",
            )
        )


def cleanup_user(user_id: UUID) -> None:
    with SessionLocal.begin() as db:
        configure_transaction(db)

        db.execute(delete(User).where(User.id == user_id))

    print("CLEANUP: Test records removed")


def issue_as_transaction_b(
    user_id: UUID,
    pid_queue: Queue[int],
) -> str:
    with SessionLocal() as db:
        configure_transaction(db)

        pid = db.scalar(text("SELECT pg_backend_pid()"))
        assert pid is not None

        pid_queue.put(pid)

        try:
            create_session(db, user_id)
            db.commit()

            return "issued"

        except SessionUnavailableError:
            db.rollback()

            return "rejected"


def deactivate_as_transaction_b(
    user_id: UUID,
    pid_queue: Queue[int],
) -> None:
    with SessionLocal.begin() as db:
        configure_transaction(db)

        pid = db.scalar(text("SELECT pg_backend_pid()"))
        assert pid is not None

        pid_queue.put(pid)

        db.execute(update(User).where(User.id == user_id).values(is_active=False))


def run_account_change_first(
    *,
    delete_user: bool,
) -> None:
    user_id = uuid4()

    try:
        setup_user(user_id)

        pid_queue: Queue[int] = Queue()

        with ThreadPoolExecutor(max_workers=1) as executor:
            with SessionLocal() as db_a:
                configure_transaction(db_a)

                if delete_user:
                    db_a.execute(delete(User).where(User.id == user_id))
                    print("Transaction A: User deleted")

                else:
                    db_a.execute(
                        update(User).where(User.id == user_id).values(is_active=False)
                    )
                    print("Transaction A: User deactivated")

                pid_a = db_a.scalar(text("SELECT pg_backend_pid()"))
                assert pid_a is not None

                future = executor.submit(
                    issue_as_transaction_b,
                    user_id,
                    pid_queue,
                )

                try:
                    pid_b = pid_queue.get(timeout=10)

                    assert pid_a != pid_b

                    wait_for_lock(db_a, pid_a, pid_b)

                    print("PASS: Session issuance is blocked")

                    db_a.commit()

                finally:
                    db_a.rollback()

            result = future.result(timeout=20)

        assert result == "rejected"

        with SessionLocal() as db:
            configure_transaction(db)

            count = db.scalar(
                select(func.count())
                .select_from(UserSession)
                .where(UserSession.user_id == user_id)
            )

            assert count == 0

            user = db.get(User, user_id)

            if delete_user:
                assert user is None
            else:
                assert user is not None
                assert user.is_active is False

        print("PASS: Session issuance rejected")
        print("PASS: No session created")

    finally:
        cleanup_user(user_id)


def run_issuance_first() -> None:
    user_id = uuid4()

    try:
        setup_user(user_id)

        pid_queue: Queue[int] = Queue()

        with ThreadPoolExecutor(max_workers=1) as executor:
            with SessionLocal() as db_a:
                configure_transaction(db_a)

                issued = create_session(db_a, user_id)

                print("Transaction A: Session created")

                pid_a = db_a.scalar(text("SELECT pg_backend_pid()"))
                assert pid_a is not None

                future = executor.submit(
                    deactivate_as_transaction_b,
                    user_id,
                    pid_queue,
                )

                try:
                    pid_b = pid_queue.get(timeout=10)

                    assert pid_a != pid_b

                    wait_for_lock(db_a, pid_a, pid_b)

                    print("PASS: User deactivation is blocked")

                    db_a.commit()

                finally:
                    db_a.rollback()

            future.result(timeout=20)

        with SessionLocal() as db:
            configure_transaction(db)

            user = db.get(User, user_id)
            session = db.get(
                UserSession,
                issued.session_id,
            )

            assert user is not None
            assert user.is_active is False
            assert session is not None

            assert (
                authenticate_session(
                    db,
                    issued.token,
                )
                is None
            )

        print("PASS: Session issuance succeeded")
        print("PASS: Authentication rejected after deactivation")

    finally:
        cleanup_user(user_id)


def main() -> None:
    print("\n=== CASE A: DEACTIVATION FIRST ===")
    run_account_change_first(delete_user=False)

    print("\n=== CASE B: DELETION FIRST ===")
    run_account_change_first(delete_user=True)

    print("\n=== CASE C: ISSUANCE FIRST ===")
    run_issuance_first()

    print("\nALL SESSION ISSUANCE TESTS PASSED")


if __name__ == "__main__":
    main()
