from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.tokens import (
    generate_token,
    hash_token,
    is_valid_token,
)
from app.models import User, UserSession

SESSION_TTL = timedelta(hours=24)
SESSION_IDLE_TIMEOUT = timedelta(minutes=60)


class SessionUnavailableError(Exception):
    """セッションを発行できないユーザー。"""


@dataclass(frozen=True)
class IssuedSession:
    session_id: UUID
    token: str = field(repr=False)
    expires_at: datetime


def _utc_now() -> datetime:
    return datetime.now(UTC)


def _lock_session(
    db: Session,
    token: str,
) -> UUID | None:
    if not is_valid_token(token):
        return None

    return db.scalar(
        select(UserSession.id)
        .where(UserSession.token_hash == hash_token(token))
        .with_for_update()
    )


def create_session(
    db: Session,
    user_id: UUID,
) -> IssuedSession:
    active_user_id = db.scalar(
        select(User.id)
        .where(
            User.id == user_id,
            User.is_active.is_(True),
        )
        .with_for_update()
    )

    if active_user_id is None:
        raise SessionUnavailableError("User is unavailable.")

    now = _utc_now()
    token = generate_token()
    expires_at = now + SESSION_TTL

    session = UserSession(
        user_id=user_id,
        token_hash=hash_token(token),
        expires_at=expires_at,
        last_seen_at=now,
    )

    db.add(session)
    db.flush()

    return IssuedSession(
        session_id=session.id,
        token=token,
        expires_at=expires_at,
    )


def authenticate_session(
    db: Session,
    token: str,
) -> UUID | None:
    session_id = _lock_session(db, token)

    if session_id is None:
        return None

    now = _utc_now()

    active_users = select(User.id).where(User.is_active.is_(True))

    return db.scalar(
        update(UserSession)
        .where(
            UserSession.id == session_id,
            UserSession.revoked_at.is_(None),
            UserSession.expires_at > now,
            UserSession.last_seen_at > now - SESSION_IDLE_TIMEOUT,
            UserSession.user_id.in_(active_users),
        )
        .values(last_seen_at=now)
        .returning(UserSession.user_id)
        .execution_options(synchronize_session="fetch")
    )


def revoke_session(
    db: Session,
    token: str,
) -> bool:
    session_id = _lock_session(db, token)

    if session_id is None:
        return False

    revoked_id = db.scalar(
        update(UserSession)
        .where(
            UserSession.id == session_id,
            UserSession.revoked_at.is_(None),
        )
        .values(revoked_at=_utc_now())
        .returning(UserSession.id)
        .execution_options(synchronize_session="fetch")
    )

    return revoked_id is not None
