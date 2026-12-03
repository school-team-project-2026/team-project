from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.core.tokens import generate_token, hash_token
from app.db.base import Base
from app.models import User, UserSession
from app.services import session_service as service

NOW = datetime(2026, 12, 2, 0, 0, tzinfo=UTC)


@pytest.fixture
def db(
    monkeypatch: pytest.MonkeyPatch,
) -> Iterator[Session]:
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


def set_time(
    monkeypatch: pytest.MonkeyPatch,
    now: datetime,
) -> None:
    monkeypatch.setattr(service, "_utc_now", lambda: now)


def test_create_session(db: Session) -> None:
    user = make_user(db)

    issued = service.create_session(db, user.id)

    session = db.get(
        UserSession,
        issued.session_id,
    )

    assert session is not None
    assert session.user_id == user.id
    assert session.token_hash == hash_token(issued.token)
    assert session.token_hash != issued.token
    assert issued.expires_at == NOW + timedelta(hours=24)
    assert session.revoked_at is None
    assert issued.token not in repr(issued)


@pytest.mark.parametrize(
    "state",
    ["missing", "inactive"],
)
def test_unavailable_user_cannot_create_session(
    db: Session,
    state: str,
) -> None:
    user_id = uuid4()

    if state == "inactive":
        user = make_user(db)
        user.is_active = False
        db.flush()
        user_id = user.id

    with pytest.raises(service.SessionUnavailableError):
        service.create_session(db, user_id)


def test_authentication_updates_last_seen(
    db: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    user = make_user(db)
    issued = service.create_session(db, user.id)

    later = NOW + timedelta(minutes=30)
    set_time(monkeypatch, later)

    assert service.authenticate_session(db, issued.token) == user.id

    session = db.get(
        UserSession,
        issued.session_id,
    )

    assert session is not None
    db.refresh(session)

    assert session.last_seen_at.replace(tzinfo=UTC) == later

    assert session.expires_at.replace(tzinfo=UTC) == issued.expires_at


@pytest.mark.parametrize(
    "state",
    [
        "missing",
        "malformed",
        "absolute_boundary",
        "idle_boundary",
        "revoked",
        "inactive",
        "deleted",
    ],
)
def test_invalid_session_is_rejected(
    db: Session,
    state: str,
) -> None:
    user = make_user(db)
    issued = service.create_session(db, user.id)

    session = db.get(
        UserSession,
        issued.session_id,
    )
    assert session is not None

    token = issued.token

    match state:
        case "missing":
            token = generate_token()

        case "malformed":
            token = "invalid token!"

        case "absolute_boundary":
            session.expires_at = NOW

        case "idle_boundary":
            session.last_seen_at = NOW - timedelta(minutes=60)

        case "revoked":
            session.revoked_at = NOW

        case "inactive":
            user.is_active = False

        case "deleted":
            db.delete(user)

    db.flush()

    assert service.authenticate_session(db, token) is None


def test_activity_does_not_extend_absolute_expiry(
    db: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    user = make_user(db)
    issued = service.create_session(db, user.id)

    for minutes in range(30, 24 * 60, 30):
        set_time(
            monkeypatch,
            NOW + timedelta(minutes=minutes),
        )

        assert service.authenticate_session(db, issued.token) == user.id

    set_time(
        monkeypatch,
        NOW + timedelta(hours=24),
    )

    assert service.authenticate_session(db, issued.token) is None


def test_revoke_only_target_session(
    db: Session,
) -> None:
    user = make_user(db)

    first = service.create_session(db, user.id)
    second = service.create_session(db, user.id)

    assert service.revoke_session(db, first.token) is True

    assert service.revoke_session(db, first.token) is False

    assert service.authenticate_session(db, first.token) is None

    assert service.authenticate_session(db, second.token) == user.id


def test_session_creation_can_be_rolled_back(
    db: Session,
) -> None:
    user = make_user(db)
    user_id = user.id
    db.commit()

    issued = service.create_session(db, user_id)

    db.rollback()

    assert (
        db.get(
            UserSession,
            issued.session_id,
        )
        is None
    )

    assert db.get(User, user_id) is not None


def test_session_updates_can_be_rolled_back(
    db: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    user = make_user(db)
    user_id = user.id

    issued = service.create_session(db, user_id)
    db.commit()

    set_time(
        monkeypatch,
        NOW + timedelta(minutes=30),
    )

    assert service.authenticate_session(db, issued.token) == user_id

    assert service.revoke_session(db, issued.token)

    db.rollback()

    session = db.get(
        UserSession,
        issued.session_id,
    )

    assert session is not None
    assert session.revoked_at is None
    assert session.last_seen_at.replace(tzinfo=UTC) == NOW

    assert service.authenticate_session(db, issued.token) == user_id
