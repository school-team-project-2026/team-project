from collections.abc import Generator
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.core.tokens import generate_token
from app.db.base import Base
from app.models import Invitation, User
from app.services import invitation_service
from app.services.invitation_service import (
    InvitationUnavailableError,
    consume_invitation_by_id,
    create_invitation,
    find_active_invitation_id,
    validate_invitation,
)

NOW = datetime(2030, 1, 1, tzinfo=UTC)


@pytest.fixture
def db() -> Generator[Session]:
    engine = create_engine("sqlite://")

    try:
        with engine.connect() as connection:
            connection.exec_driver_sql("PRAGMA foreign_keys=ON")

        Base.metadata.create_all(
            engine,
            tables=[
                User.__table__,
                Invitation.__table__,
            ],
        )

        with Session(
            engine,
            expire_on_commit=False,
        ) as session:
            yield session

    finally:
        engine.dispose()


@pytest.fixture(autouse=True)
def fixed_clock(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        invitation_service,
        "_utc_now",
        lambda: NOW,
    )


@pytest.fixture
def user_id(db: Session) -> UUID:
    user = User(
        display_name="Test User",
        is_active=True,
    )

    db.add(user)
    db.flush()

    result = user.id

    db.commit()

    return result


def test_find_active_invitation_id(
    db: Session,
) -> None:
    issued = create_invitation(db)

    result = find_active_invitation_id(
        db,
        issued.token,
    )

    assert result == issued.invitation_id
    assert validate_invitation(db, issued.token)


@pytest.mark.parametrize(
    "token",
    [
        "",
        "invalid-token",
        generate_token(),
    ],
)
def test_unavailable_token_returns_none(
    db: Session,
    token: str,
) -> None:
    assert (
        find_active_invitation_id(
            db,
            token,
        )
        is None
    )


@pytest.mark.parametrize(
    "state",
    [
        "expired",
        "expiry_boundary",
        "used",
        "revoked",
    ],
)
def test_unavailable_invitation_is_rejected(
    db: Session,
    user_id: UUID,
    state: str,
) -> None:
    issued = create_invitation(db)

    invitation = db.get(
        Invitation,
        issued.invitation_id,
    )

    assert invitation is not None

    if state == "expired":
        invitation.expires_at = NOW - timedelta(seconds=1)

    elif state == "expiry_boundary":
        invitation.expires_at = NOW

    elif state == "used":
        invitation.used_at = NOW
        invitation.used_by = user_id

    elif state == "revoked":
        invitation.revoked_at = NOW

    db.flush()

    assert (
        find_active_invitation_id(
            db,
            issued.token,
        )
        is None
    )

    with pytest.raises(InvitationUnavailableError):
        consume_invitation_by_id(
            db,
            issued.invitation_id,
            user_id,
        )


def test_unknown_invitation_id_is_rejected(
    db: Session,
    user_id: UUID,
) -> None:
    with pytest.raises(InvitationUnavailableError):
        consume_invitation_by_id(
            db,
            uuid4(),
            user_id,
        )


def test_consume_invitation_by_id(
    db: Session,
    user_id: UUID,
) -> None:
    issued = create_invitation(db)

    db.commit()
    db.expunge_all()

    invitation = db.get(
        Invitation,
        issued.invitation_id,
    )

    assert invitation is not None
    assert invitation.used_at is None

    consumed_id = consume_invitation_by_id(
        db,
        issued.invitation_id,
        user_id,
    )

    assert consumed_id == issued.invitation_id

    # 読み込み済みORMオブジェクトにも
    # 更新が正しく反映されることを確認
    assert invitation.used_at is not None
    assert invitation.used_by == user_id

    assert (
        find_active_invitation_id(
            db,
            issued.token,
        )
        is None
    )

    # 二重消費を拒否する
    with pytest.raises(InvitationUnavailableError):
        consume_invitation_by_id(
            db,
            issued.invitation_id,
            user_id,
        )


def test_consumption_by_id_can_be_rolled_back(
    db: Session,
    user_id: UUID,
) -> None:
    issued = create_invitation(db)

    db.commit()

    consume_invitation_by_id(
        db,
        issued.invitation_id,
        user_id,
    )

    db.rollback()

    invitation = db.get(
        Invitation,
        issued.invitation_id,
    )

    assert invitation is not None
    assert invitation.used_at is None
    assert invitation.used_by is None

    assert (
        find_active_invitation_id(
            db,
            issued.token,
        )
        == issued.invitation_id
    )
