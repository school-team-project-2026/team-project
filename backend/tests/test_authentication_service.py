from collections.abc import Generator
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from app.auth.google_discovery import GOOGLE_ISSUER
from app.auth.google_id_token import VerifiedGoogleIdentity
from app.core.tokens import hash_token
from app.db.base import Base
from app.models import (
    ExternalIdentity,
    Invitation,
    User,
    UserSession,
)
from app.services import (
    authentication_service,
    invitation_service,
)
from app.services.authentication_service import (
    DEFAULT_DISPLAY_NAME,
    authenticate_google_user,
)
from app.services.invitation_service import (
    InvitationUnavailableError,
    create_invitation,
)
from app.services.session_service import (
    IssuedSession,
    SessionUnavailableError,
    authenticate_session,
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
                ExternalIdentity.__table__,
                Invitation.__table__,
                UserSession.__table__,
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


def make_identity(
    subject: str = "google-user-123",
    display_name: str | None = "Test User",
) -> VerifiedGoogleIdentity:
    return VerifiedGoogleIdentity(
        issuer=GOOGLE_ISSUER,
        subject=subject,
        display_name=display_name,
    )


def count_records(
    db: Session,
) -> tuple[int, int, int]:
    return (
        db.scalar(select(func.count()).select_from(User)) or 0,
        db.scalar(select(func.count()).select_from(ExternalIdentity)) or 0,
        db.scalar(select(func.count()).select_from(UserSession)) or 0,
    )


def test_new_google_user_registration(
    db: Session,
) -> None:
    with db.begin():
        issued_invitation = create_invitation(db)

    with db.begin():
        result = authenticate_google_user(
            db,
            make_identity(),
            invitation_id=issued_invitation.invitation_id,
        )

    assert result.is_new_user is True

    user = db.get(User, result.user_id)

    assert user is not None
    assert user.display_name == "Test User"
    assert user.is_active is True

    external_identity = db.scalar(select(ExternalIdentity))

    assert external_identity is not None
    assert external_identity.user_id == result.user_id
    assert external_identity.issuer == GOOGLE_ISSUER
    assert external_identity.subject == "google-user-123"

    invitation = db.get(
        Invitation,
        issued_invitation.invitation_id,
    )

    assert invitation is not None
    assert invitation.used_at is not None
    assert invitation.used_by == result.user_id

    session = db.get(
        UserSession,
        result.session.session_id,
    )

    assert session is not None
    assert session.user_id == result.user_id

    assert session.token_hash == hash_token(result.session.token)

    assert session.token_hash != result.session.token
    assert result.session.token not in repr(result)

    assert (
        authenticate_session(
            db,
            result.session.token,
        )
        == result.user_id
    )

    assert count_records(db) == (1, 1, 1)


@pytest.mark.parametrize(
    "with_invitation",
    [False, True],
)
def test_existing_google_user_login(
    db: Session,
    with_invitation: bool,
) -> None:
    with db.begin():
        first_invitation = create_invitation(db)

        first_result = authenticate_google_user(
            db,
            make_identity(),
            invitation_id=first_invitation.invitation_id,
        )

        second_invitation = create_invitation(db) if with_invitation else None

    with db.begin():
        second_result = authenticate_google_user(
            db,
            make_identity(display_name="Changed Name"),
            invitation_id=(
                second_invitation.invitation_id
                if second_invitation is not None
                else None
            ),
        )

    assert second_result.is_new_user is False
    assert second_result.user_id == first_result.user_id

    assert second_result.session.session_id != first_result.session.session_id

    assert count_records(db) == (1, 1, 2)

    user = db.get(User, first_result.user_id)

    assert user is not None
    assert user.display_name == "Test User"

    if second_invitation is not None:
        invitation = db.get(
            Invitation,
            second_invitation.invitation_id,
        )

        assert invitation is not None
        assert invitation.used_at is None
        assert invitation.used_by is None


def test_inactive_google_user_is_rejected(
    db: Session,
) -> None:
    with db.begin():
        invitation = create_invitation(db)

        result = authenticate_google_user(
            db,
            make_identity(),
            invitation_id=invitation.invitation_id,
        )

        user = db.get(User, result.user_id)

        assert user is not None
        user.is_active = False

    with pytest.raises(SessionUnavailableError):
        with db.begin():
            authenticate_google_user(
                db,
                make_identity(),
            )

    assert count_records(db) == (1, 1, 1)


@pytest.mark.parametrize(
    "state",
    [
        "missing",
        "unknown",
        "expired",
        "used",
        "revoked",
    ],
)
def test_registration_without_valid_invitation(
    db: Session,
    state: str,
) -> None:
    invitation_id = None

    if state == "unknown":
        invitation_id = uuid4()

    elif state != "missing":
        with db.begin():
            issued = create_invitation(db)

            invitation_id = issued.invitation_id

            invitation = db.get(
                Invitation,
                invitation_id,
            )

            assert invitation is not None

            if state == "expired":
                invitation.expires_at = NOW - timedelta(seconds=1)

            elif state == "used":
                invitation.used_at = NOW

            elif state == "revoked":
                invitation.revoked_at = NOW

    with pytest.raises(InvitationUnavailableError):
        with db.begin():
            authenticate_google_user(
                db,
                make_identity(),
                invitation_id=invitation_id,
            )

    assert count_records(db) == (0, 0, 0)


@pytest.mark.parametrize(
    ("display_name", "expected"),
    [
        (None, DEFAULT_DISPLAY_NAME),
        ("   ", DEFAULT_DISPLAY_NAME),
        ("a" * 101, "a" * 100),
        ("Test\x00 User", "Test User"),
    ],
)
def test_display_name_normalization(
    db: Session,
    display_name: str | None,
    expected: str,
) -> None:
    with db.begin():
        invitation = create_invitation(db)

        result = authenticate_google_user(
            db,
            make_identity(display_name=display_name),
            invitation_id=invitation.invitation_id,
        )

    user = db.get(User, result.user_id)

    assert user is not None
    assert user.display_name == expected


def test_registration_can_be_rolled_back(
    db: Session,
) -> None:
    with db.begin():
        invitation = create_invitation(db)

    authenticate_google_user(
        db,
        make_identity(),
        invitation_id=invitation.invitation_id,
    )

    assert count_records(db) == (1, 1, 1)

    db.rollback()

    assert count_records(db) == (0, 0, 0)

    restored = db.get(
        Invitation,
        invitation.invitation_id,
    )

    assert restored is not None
    assert restored.used_at is None
    assert restored.used_by is None


def test_failure_after_session_creation_rolls_back(
    db: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    original_create_session = authentication_service.create_session

    def failing_create_session(
        db: Session,
        user_id: UUID,
    ) -> IssuedSession:
        original_create_session(
            db,
            user_id,
        )

        assert count_records(db) == (1, 1, 1)

        raise RuntimeError("Simulated failure after session creation.")

    with db.begin():
        invitation = create_invitation(db)

    monkeypatch.setattr(
        authentication_service,
        "create_session",
        failing_create_session,
    )

    with pytest.raises(
        RuntimeError,
        match="Simulated failure",
    ):
        with db.begin():
            authenticate_google_user(
                db,
                make_identity(),
                invitation_id=invitation.invitation_id,
            )

    assert count_records(db) == (0, 0, 0)

    restored = db.get(
        Invitation,
        invitation.invitation_id,
    )

    assert restored is not None
    assert restored.used_at is None
    assert restored.used_by is None
