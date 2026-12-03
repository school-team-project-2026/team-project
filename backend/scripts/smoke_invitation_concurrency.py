from concurrent.futures import ThreadPoolExecutor
from queue import Queue
from time import monotonic, sleep
from uuid import UUID, uuid4

from sqlalchemy import delete, text
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models import Invitation, User
from app.services.invitation_service import (
    InvitationUnavailableError,
    consume_invitation,
    create_invitation,
)


def configure_transaction(db: Session) -> None:
    db.execute(text("SET LOCAL lock_timeout = '10s'"))
    db.execute(text("SET LOCAL statement_timeout = '15s'"))

    isolation = db.scalar(text("SHOW transaction_isolation"))

    assert isolation == "read committed"


def wait_for_lock(
    db: Session,
    blocker_pid: int,
    waiting_pid: int,
) -> None:
    deadline = monotonic() + 5

    while monotonic() < deadline:
        blocked = db.scalar(
            text("SELECT :blocker = ANY(pg_blocking_pids(:waiting))"),
            {
                "blocker": blocker_pid,
                "waiting": waiting_pid,
            },
        )

        if blocked:
            return

        sleep(0.05)

    raise AssertionError("Transaction B did not enter lock wait.")


def consume_as_user_b(
    token: str,
    user_id: UUID,
    pid_queue: Queue[int],
) -> str:
    with SessionLocal() as db:
        configure_transaction(db)

        user = User(
            id=user_id,
            display_name="Concurrency Test B",
        )

        db.add(user)
        db.flush()

        pid = db.scalar(text("SELECT pg_backend_pid()"))
        assert pid is not None

        pid_queue.put(pid)

        try:
            consume_invitation(db, token, user_id)
            db.commit()
            return "success"

        except InvitationUnavailableError:
            db.rollback()
            return "rejected"


def run_case(*, commit_first: bool) -> None:
    user_a_id = uuid4()
    user_b_id = uuid4()

    # 招待を事前に確定させ、両Sessionから参照可能にする。
    with SessionLocal.begin() as db:
        issued = create_invitation(db)

    invitation_id = issued.invitation_id

    try:
        pid_queue: Queue[int] = Queue()

        with ThreadPoolExecutor(max_workers=1) as executor:
            with SessionLocal() as db_a:
                configure_transaction(db_a)

                user_a = User(
                    id=user_a_id,
                    display_name="Concurrency Test A",
                )

                db_a.add(user_a)
                db_a.flush()

                consume_invitation(
                    db_a,
                    issued.token,
                    user_a_id,
                )

                print("PASS: Transaction A consumed invitation")

                pid_a = db_a.scalar(text("SELECT pg_backend_pid()"))
                assert pid_a is not None

                future = executor.submit(
                    consume_as_user_b,
                    issued.token,
                    user_b_id,
                    pid_queue,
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
                    # 例外発生時にもロックを解放する。
                    db_a.rollback()

            result_b = future.result(timeout=20)

        # 独立したSessionから最終状態を確認する。
        with SessionLocal() as db:
            invitation = db.get(
                Invitation,
                invitation_id,
            )

            assert invitation is not None
            assert invitation.used_at is not None

            user_a = db.get(User, user_a_id)
            user_b = db.get(User, user_b_id)

            if commit_first:
                assert result_b == "rejected"
                assert invitation.used_by == user_a_id
                assert user_a is not None
                assert user_b is None

                print("PASS: Only User A registered")

            else:
                assert result_b == "success"
                assert invitation.used_by == user_b_id
                assert user_a is None
                assert user_b is not None

                print("PASS: Only User B registered")

    finally:
        # このテストで作成したレコードだけを削除する。
        with SessionLocal.begin() as db:
            db.execute(delete(Invitation).where(Invitation.id == invitation_id))

            db.execute(delete(User).where(User.id.in_([user_a_id, user_b_id])))

        print("CLEANUP: Test records removed")


def main() -> None:
    print("\n=== CASE A: COMMIT ===")
    run_case(commit_first=True)

    print("\n=== CASE B: ROLLBACK ===")
    run_case(commit_first=False)

    print("\nALL CONCURRENCY TESTS PASSED")


if __name__ == "__main__":
    main()
