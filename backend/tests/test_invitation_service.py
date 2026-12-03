from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.core.tokens import generate_token, hash_token
from app.db.base import Base
from app.models import Invitation, User
from app.services import invitation_service as service

NOW = datetime(2026, 12, 2, 0, 0, tzinfo=UTC)


@pytest.fixture
def db(monkeypatch: pytest.MonkeyPatch) -> Iterator[Session]:
    monkeypatch.setattr(service, "_utc_now", lambda: NOW)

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
    user = User(display_name="Test User")
    db.add(user)
    db.flush()
    return user


def test_create_invitation(db: Session) -> None:
    issued = service.create_invitation(db)

    invitation = db.get(
        Invitation,
        issued.invitation_id,
    )

    assert invitation is not None
    assert invitation.token_hash == hash_token(issued.token)
    assert invitation.token_hash != issued.token

    assert issued.expires_at == NOW + timedelta(days=7)
    assert invitation.used_at is None
    assert invitation.used_by is None
    assert invitation.revoked_at is None

    assert issued.token not in repr(issued)
    assert service.validate_invitation(db, issued.token)


@pytest.mark.parametrize(
    "state",
    [
        "missing",
        "expired",
        "expiry_boundary",
        "used",
        "revoked",
    ],
)
def test_unavailable_invitation(
    db: Session,
    state: str,
) -> None:
    user = make_user(db)
    issued = service.create_invitation(db)

    invitation = db.get(
        Invitation,
        issued.invitation_id,
    )
    assert invitation is not None

    token = issued.token
    invitation_id = issued.invitation_id

    match state:
        case "missing":
            token = generate_token()
            invitation_id = uuid4()
        case "expired":
            invitation.expires_at = NOW - timedelta(seconds=1)

        case "expiry_boundary":
            invitation.expires_at = NOW

        case "used":
            invitation.used_at = NOW
            invitation.used_by = user.id

        case "revoked":
            invitation.revoked_at = NOW

    db.flush()

    assert not service.validate_invitation(db, token)

    with pytest.raises(service.InvitationUnavailableError):
        service.consume_invitation(db, token, user.id)

    with pytest.raises(service.InvitationUnavailableError):
        service.revoke_invitation(db, invitation_id)


def test_consume_invitation(db: Session) -> None:
    user = make_user(db)
    issued = service.create_invitation(db)

    consumed_id = service.consume_invitation(
        db,
        issued.token,
        user.id,
    )

    assert consumed_id == issued.invitation_id

    invitation = db.get(Invitation, consumed_id)
    assert invitation is not None
    assert invitation.used_at is not None
    assert invitation.used_by == user.id

    assert not service.validate_invitation(
        db,
        issued.token,
    )

    second_user = make_user(db)

    with pytest.raises(service.InvitationUnavailableError):
        service.consume_invitation(
            db,
            issued.token,
            second_user.id,
        )

    db.refresh(invitation)

    assert invitation.used_by == user.id


def test_revoke_invitation(db: Session) -> None:
    issued = service.create_invitation(db)

    revoked_id = service.revoke_invitation(
        db,
        issued.invitation_id,
    )

    invitation = db.get(Invitation, revoked_id)

    assert revoked_id == issued.invitation_id
    assert invitation is not None
    assert invitation.revoked_at is not None
    assert invitation.used_at is None
    assert invitation.used_by is None

    assert not service.validate_invitation(
        db,
        issued.token,
    )

    with pytest.raises(service.InvitationUnavailableError):
        service.revoke_invitation(db, revoked_id)


def test_user_creation_and_invitation_consumption_rollback(
    db: Session,
) -> None:
    issued = service.create_invitation(db)
    db.commit()

    user = make_user(db)
    user_id = user.id

    service.consume_invitation(
        db,
        issued.token,
        user_id,
    )

    assert not service.validate_invitation(
        db,
        issued.token,
    )

    db.rollback()

    assert db.get(User, user_id) is None

    invitation = db.get(
        Invitation,
        issued.invitation_id,
    )

    assert invitation is not None
    assert invitation.used_at is None
    assert invitation.used_by is None

    assert service.validate_invitation(
        db,
        issued.token,
    )


def test_invitation_creation_can_be_rolled_back(
    db: Session,
) -> None:
    issued = service.create_invitation(db)

    db.rollback()

    assert (
        db.get(
            Invitation,
            issued.invitation_id,
        )
        is None
    )


def test_invitation_remains_used_after_user_deletion(
    db: Session,
) -> None:
    user = make_user(db)
    issued = service.create_invitation(db)

    service.consume_invitation(
        db,
        issued.token,
        user.id,
    )

    db.delete(user)
    db.flush()
    db.expire_all()

    invitation = db.get(
        Invitation,
        issued.invitation_id,
    )

    assert invitation is not None
    assert invitation.used_by is None
    assert invitation.used_at is not None

    assert not service.validate_invitation(
        db,
        issued.token,
    )

    another_user = make_user(db)

    with pytest.raises(service.InvitationUnavailableError):
        service.consume_invitation(
            db,
            issued.token,
            another_user.id,
        )


def test_consume_loaded_invitation(db: Session) -> None:
    user = make_user(db)
    user_id = user.id
    issued = service.create_invitation(db)

    db.commit()
    db.expunge_all()

    invitation = db.get(
        Invitation,
        issued.invitation_id,
    )
    assert invitation is not None

    result = service.consume_invitation(
        db,
        issued.token,
        user_id,
    )

    assert result == issued.invitation_id
    assert invitation.used_at is not None
    assert invitation.used_by == user_id


def test_revoke_loaded_invitation(db: Session) -> None:
    issued = service.create_invitation(db)

    db.commit()
    db.expunge_all()

    invitation = db.get(
        Invitation,
        issued.invitation_id,
    )
    assert invitation is not None

    result = service.revoke_invitation(
        db,
        issued.invitation_id,
    )

    assert result == issued.invitation_id
    assert invitation.revoked_at is not None


@pytest.mark.parametrize(
    "token",
    [
        "",
        "a" * 42,
        "!" * 43,
        "a" * 10000,
    ],
)
@pytest.mark.parametrize(
    "operation",
    ["validate", "consume"],
)
def test_malformed_token_rejected_before_lookup(
    db: Session,
    monkeypatch: pytest.MonkeyPatch,
    token: str,
    operation: str,
) -> None:
    def unexpected_call(*args, **kwargs):
        pytest.fail("Malformed token must not be hashed or queried.")

    monkeypatch.setattr(
        service,
        "hash_token",
        unexpected_call,
    )
    monkeypatch.setattr(
        db,
        "scalar",
        unexpected_call,
    )

    if operation == "validate":
        assert service.validate_invitation(db, token) is False

    else:
        with pytest.raises(service.InvitationUnavailableError):
            service.consume_invitation(db, token, uuid4())
