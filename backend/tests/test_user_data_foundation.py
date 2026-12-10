from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from sqlalchemy import create_engine, delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.tokens import generate_token, hash_token
from app.db.base import Base
from app.models import (
    ExternalIdentity,
    Invitation,
    OIDCFlow,
    PasswordCredential,
    User,
    UserSession,
)


@pytest.fixture
def auth_db() -> Iterator[Session]:
    engine = create_engine("sqlite:///:memory:")

    try:
        with engine.connect() as connection:
            connection.exec_driver_sql("PRAGMA foreign_keys = ON")

            Base.metadata.create_all(connection)
            connection.commit()

            with Session(bind=connection) as session:
                yield session
    finally:
        engine.dispose()


def make_user(db: Session) -> User:
    user = User(display_name="テストユーザー")
    db.add(user)
    db.flush()
    return user


def make_auth_records(user_id: UUID) -> dict:
    now = datetime.now(UTC)

    return {
        "identity": ExternalIdentity(
            user_id=user_id,
            issuer="https://accounts.google.com",
            subject="test-subject",
        ),
        "password": PasswordCredential(
            user_id=user_id,
            login_email="test@example.com",
            password_hash="test-password-hash",
        ),
        "session": UserSession(
            user_id=user_id,
            token_hash="a" * 64,
            expires_at=now + timedelta(hours=24),
        ),
        "invitation": Invitation(
            token_hash="b" * 64,
            expires_at=now + timedelta(days=7),
            used_at=now,
            used_by=user_id,
        ),
    }


def test_user_default_values(auth_db: Session) -> None:
    user = make_user(auth_db)

    assert isinstance(user.id, UUID)
    assert user.display_name == "テストユーザー"
    assert user.is_active is True
    assert user.created_at is not None
    assert user.updated_at is not None


def test_unused_invitation_can_be_created(
    auth_db: Session,
) -> None:
    invitation = Invitation(
        token_hash="c" * 64,
        expires_at=datetime.now(UTC) + timedelta(days=7),
    )

    auth_db.add(invitation)
    auth_db.flush()

    assert isinstance(invitation.id, UUID)
    assert invitation.used_at is None
    assert invitation.used_by is None
    assert invitation.revoked_at is None


@pytest.mark.parametrize(
    "record_type",
    ["identity", "password", "session", "invitation"],
)
def test_duplicate_auth_values_are_rejected(
    auth_db: Session,
    record_type: str,
) -> None:
    user_a = make_user(auth_db)
    user_b = make_user(auth_db)

    first = make_auth_records(user_a.id)[record_type]
    second = make_auth_records(user_b.id)[record_type]

    auth_db.add(first)
    auth_db.flush()

    auth_db.add(second)

    with pytest.raises(IntegrityError):
        auth_db.flush()

    auth_db.rollback()


def test_user_cannot_have_multiple_password_credentials(
    auth_db: Session,
) -> None:
    user = make_user(auth_db)

    auth_db.add(
        PasswordCredential(
            user_id=user.id,
            login_email="first@example.com",
            password_hash="test-hash-1",
        )
    )
    auth_db.flush()

    auth_db.expunge_all()

    auth_db.add(
        PasswordCredential(
            user_id=user.id,
            login_email="second@example.com",
            password_hash="test-hash-2",
        )
    )

    with pytest.raises(IntegrityError):
        auth_db.flush()

    auth_db.rollback()


@pytest.mark.parametrize(
    "record_type",
    ["identity", "password", "session", "invitation"],
)
def test_auth_record_requires_existing_user(
    auth_db: Session,
    record_type: str,
) -> None:
    nonexistent_user_id = uuid4()

    record = make_auth_records(
        nonexistent_user_id,
    )[record_type]

    auth_db.add(record)

    with pytest.raises(IntegrityError):
        auth_db.flush()

    auth_db.rollback()


def test_user_deletion_preserves_invitation_history(
    auth_db: Session,
) -> None:
    user = make_user(auth_db)
    user_id = user.id

    records = make_auth_records(user_id)

    auth_db.add_all(records.values())
    auth_db.flush()

    invitation_id = records["invitation"].id

    auth_db.expunge_all()

    original_invitation = auth_db.get(
        Invitation,
        invitation_id,
    )
    assert original_invitation is not None

    original_used_at = original_invitation.used_at

    auth_db.execute(delete(User).where(User.id == user_id))
    auth_db.flush()
    auth_db.expunge_all()

    assert auth_db.get(User, user_id) is None

    assert auth_db.scalars(select(ExternalIdentity)).all() == []

    assert auth_db.scalars(select(PasswordCredential)).all() == []

    assert auth_db.scalars(select(UserSession)).all() == []

    invitation = auth_db.get(
        Invitation,
        invitation_id,
    )

    assert invitation is not None
    assert invitation.used_by is None
    assert invitation.used_at == original_used_at
    assert invitation.used_at is not None


def test_invitation_used_by_requires_used_at(
    auth_db: Session,
) -> None:
    user = make_user(auth_db)

    invitation = Invitation(
        token_hash="d" * 64,
        expires_at=datetime.now(UTC) + timedelta(days=7),
        used_by=user.id,
        used_at=None,
    )

    auth_db.add(invitation)

    with pytest.raises(
        IntegrityError,
        match="ck_invitations_used_by_requires_used_at",
    ):
        auth_db.flush()

    auth_db.rollback()


def make_oidc_flow(
    *,
    invitation_id: UUID | None = None,
) -> OIDCFlow:
    return OIDCFlow(
        provider="google",
        state_hash=hash_token(generate_token()),
        browser_token_hash=hash_token(generate_token()),
        nonce=generate_token(),
        code_verifier=generate_token(),
        invitation_id=invitation_id,
        expires_at=datetime.now(UTC) + timedelta(minutes=10),
    )


def test_oidc_flow_can_be_created_without_invitation(
    auth_db: Session,
) -> None:
    flow = make_oidc_flow()

    auth_db.add(flow)
    auth_db.flush()

    assert isinstance(flow.id, UUID)
    assert flow.provider == "google"
    assert flow.invitation_id is None
    assert flow.created_at is not None


def test_oidc_flows_can_share_browser_token(
    auth_db: Session,
) -> None:
    first = make_oidc_flow()
    second = make_oidc_flow()

    second.browser_token_hash = first.browser_token_hash

    auth_db.add_all([first, second])
    auth_db.flush()

    assert first.id != second.id
    assert first.state_hash != second.state_hash
    assert first.browser_token_hash == second.browser_token_hash


def test_duplicate_oidc_state_is_rejected(
    auth_db: Session,
) -> None:
    first = make_oidc_flow()
    second = make_oidc_flow()

    second.state_hash = first.state_hash

    auth_db.add(first)
    auth_db.flush()

    auth_db.add(second)

    with pytest.raises(IntegrityError):
        auth_db.flush()

    auth_db.rollback()


def test_oidc_flow_rejects_missing_invitation(
    auth_db: Session,
) -> None:
    flow = make_oidc_flow(
        invitation_id=uuid4(),
    )

    auth_db.add(flow)

    with pytest.raises(IntegrityError):
        auth_db.flush()

    auth_db.rollback()


def test_oidc_flow_remains_after_invitation_deletion(
    auth_db: Session,
) -> None:
    invitation = Invitation(
        token_hash=hash_token(generate_token()),
        expires_at=datetime.now(UTC) + timedelta(days=7),
    )

    auth_db.add(invitation)
    auth_db.flush()

    flow = make_oidc_flow(
        invitation_id=invitation.id,
    )

    auth_db.add(flow)
    auth_db.flush()

    flow_id = flow.id

    auth_db.delete(invitation)
    auth_db.flush()
    auth_db.expire_all()

    remaining = auth_db.get(OIDCFlow, flow_id)

    assert remaining is not None
    assert remaining.invitation_id is None
