import argparse
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from queue import Queue
from time import monotonic, sleep
from uuid import UUID, uuid4

from sqlalchemy import create_engine, select, text
from sqlalchemy.engine import Connection, Engine
from sqlalchemy.orm import Session
from sqlalchemy.schema import CreateSchema, DropSchema

from app.core.tokens import generate_token, hash_token
from app.db.base import Base
from app.db.session import database_url
from app.models import ExternalIdentity, Invitation, User, UserSession
from app.services.authentication_service import (
    AuthenticationResult,
    GoogleIdentityConflictError,
    VerifiedGoogleIdentity,
    authenticate_google_user,
)
from app.services.invitation_service import InvitationUnavailableError

TABLES = [
    User.__table__,
    ExternalIdentity.__table__,
    Invitation.__table__,
    UserSession.__table__,
]


@dataclass(frozen=True)
class TestCase:
    name: str
    same_identity: bool
    same_invitation: bool
    commit_first: bool


CASES = [
    TestCase("same_identity_commit", True, False, True),
    TestCase("same_identity_rollback", True, False, False),
    TestCase("same_invitation_commit", False, True, True),
    TestCase("same_invitation_rollback", False, True, False),
    TestCase("same_identity_and_invitation", True, True, True),
]


def set_timeouts(connection: Connection | Session) -> None:
    connection.execute(text("SET LOCAL lock_timeout = '15s'"))
    connection.execute(text("SET LOCAL statement_timeout = '20s'"))
    connection.execute(text("SET LOCAL idle_in_transaction_session_timeout = '30s'"))


@contextmanager
def isolated_schema(engine: Engine) -> Iterator[Engine]:
    schema = f"hobbix_auth_smoke_{uuid4().hex}"

    scoped_engine = engine.execution_options(
        schema_translate_map={None: schema},
    )

    with scoped_engine.begin() as connection:
        set_timeouts(connection)
        connection.execute(CreateSchema(schema))
        Base.metadata.create_all(
            connection,
            tables=TABLES,
            checkfirst=False,
        )

    try:
        yield scoped_engine
    finally:
        try:
            with scoped_engine.begin() as connection:
                set_timeouts(connection)
                Base.metadata.drop_all(
                    connection,
                    tables=TABLES,
                    checkfirst=False,
                )
                connection.execute(DropSchema(schema))
        except Exception:
            print(f"Cleanup failed: {schema}")
            raise


def setup_transaction(db: Session) -> int:
    set_timeouts(db)

    pid = db.scalar(text("SELECT pg_backend_pid()"))
    assert pid is not None

    return int(pid)


def prepare_invitations(
    engine: Engine,
    same_invitation: bool,
) -> tuple[UUID, UUID]:
    expires_at = datetime.now(UTC) + timedelta(hours=1)

    with Session(engine, expire_on_commit=False) as db:
        with db.begin():
            set_timeouts(db)

            first = Invitation(
                token_hash=hash_token(generate_token()),
                expires_at=expires_at,
            )

            db.add(first)
            db.flush()

            if same_invitation:
                return first.id, first.id

            second = Invitation(
                token_hash=hash_token(generate_token()),
                expires_at=expires_at,
            )

            db.add(second)
            db.flush()

            return first.id, second.id


def second_registration(
    engine: Engine,
    identity: VerifiedGoogleIdentity,
    invitation_id: UUID,
    pid_queue: Queue[int],
) -> tuple[str, AuthenticationResult | None]:
    with Session(engine, expire_on_commit=False) as db:
        try:
            with db.begin():
                pid_queue.put(setup_transaction(db))

                result = authenticate_google_user(
                    db,
                    identity,
                    invitation_id=invitation_id,
                )

            return "success", result

        except GoogleIdentityConflictError:
            return "identity_conflict", None

        except InvitationUnavailableError:
            return "invitation_unavailable", None


def wait_until_blocked(
    engine: Engine,
    first_pid: int,
    second_pid: int,
) -> None:
    assert first_pid != second_pid

    deadline = monotonic() + 8

    with engine.begin() as connection:
        set_timeouts(connection)

        while monotonic() < deadline:
            blocked = connection.scalar(
                text("SELECT :first_pid = ANY(pg_blocking_pids(:second_pid))"),
                {
                    "first_pid": first_pid,
                    "second_pid": second_pid,
                },
            )

            if blocked:
                return

            sleep(0.05)

    raise TimeoutError("Expected PostgreSQL lock wait was not detected")


def verify_final_state(
    engine: Engine,
    winner: AuthenticationResult,
    winner_identity: VerifiedGoogleIdentity,
    winner_invitation_id: UUID,
    expected_invitation_count: int,
) -> None:
    with Session(engine) as db:
        set_timeouts(db)

        users = list(db.scalars(select(User)))
        identities = list(db.scalars(select(ExternalIdentity)))
        sessions = list(db.scalars(select(UserSession)))
        invitations = list(db.scalars(select(Invitation)))

        assert len(users) == 1
        assert len(identities) == 1
        assert len(sessions) == 1
        assert len(invitations) == expected_invitation_count

        assert winner.is_new_user
        assert users[0].id == winner.user_id

        assert identities[0].user_id == winner.user_id
        assert identities[0].issuer == winner_identity.issuer
        assert identities[0].subject == winner_identity.subject

        assert sessions[0].user_id == winner.user_id
        assert sessions[0].id == winner.session.session_id
        assert sessions[0].token_hash == hash_token(winner.session.token)

        used = [
            invitation for invitation in invitations if invitation.used_at is not None
        ]

        assert len(used) == 1
        assert used[0].id == winner_invitation_id
        assert used[0].used_by == winner.user_id

        for invitation in invitations:
            if invitation.id != winner_invitation_id:
                assert invitation.used_at is None
                assert invitation.used_by is None


def run_case(engine: Engine, case: TestCase) -> None:
    first_invitation_id, second_invitation_id = prepare_invitations(
        engine,
        case.same_invitation,
    )

    first_identity = VerifiedGoogleIdentity(
        issuer="https://accounts.google.com",
        subject="smoke-user-a",
        display_name="Smoke User A",
    )

    second_identity = (
        first_identity
        if case.same_identity
        else VerifiedGoogleIdentity(
            issuer="https://accounts.google.com",
            subject="smoke-user-b",
            display_name="Smoke User B",
        )
    )

    pid_queue: Queue[int] = Queue()

    with (
        Session(engine, expire_on_commit=False) as first,
        ThreadPoolExecutor(max_workers=1) as executor,
    ):
        try:
            first.begin()
            first_pid = setup_transaction(first)

            first_result = authenticate_google_user(
                first,
                first_identity,
                invitation_id=first_invitation_id,
            )

            future = executor.submit(
                second_registration,
                engine,
                second_identity,
                second_invitation_id,
                pid_queue,
            )

            second_pid = pid_queue.get(timeout=8)

            wait_until_blocked(
                engine,
                first_pid,
                second_pid,
            )

            print("  PostgreSQL lock wait: confirmed")

            if case.commit_first:
                first.commit()
            else:
                first.rollback()

            outcome, second_result = future.result(timeout=25)

        finally:
            first.rollback()

    if case.commit_first:
        expected = (
            "identity_conflict" if case.same_identity else "invitation_unavailable"
        )

        assert outcome == expected
        assert second_result is None

        winner = first_result
        winner_identity = first_identity
        winner_invitation_id = first_invitation_id

    else:
        assert outcome == "success"
        assert second_result is not None

        winner = second_result
        winner_identity = second_identity
        winner_invitation_id = second_invitation_id

    verify_final_state(
        engine,
        winner,
        winner_identity,
        winner_invitation_id,
        expected_invitation_count=1 if case.same_invitation else 2,
    )

    print(f"  Second registration: {outcome}")
    print("  Final database state: OK")


def main() -> None:
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--confirm-dev-db",
        action="store_true",
        help="Confirm that the configured database is for development.",
    )

    args = parser.parse_args()

    if not args.confirm_dev_db:
        parser.error("--confirm-dev-db is required")

    engine = create_engine(
        database_url,
        connect_args={"connect_timeout": 5},
        pool_pre_ping=True,
        hide_parameters=True,
        isolation_level="READ COMMITTED",
    )

    try:
        if engine.dialect.name != "postgresql":
            raise RuntimeError("PostgreSQL is required")

        print(f"Database host: {engine.url.host}")
        print(f"Database name: {engine.url.database}")

        for case in CASES:
            print(f"\n========== {case.name} ==========")

            with isolated_schema(engine) as scoped_engine:
                run_case(scoped_engine, case)

            print(f"PASS: {case.name}")

        print(f"\n{len(CASES)}/{len(CASES)} concurrency tests passed.")

    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
