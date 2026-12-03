from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.orm import Session
from sqlalchemy.sql.elements import ColumnElement

from app.core.tokens import (
    generate_token,
    hash_token,
    is_valid_token,
)
from app.models import Invitation

INVITATION_TTL = timedelta(days=7)


class InvitationUnavailableError(Exception):
    """招待が存在しない、または利用できない。"""


@dataclass(frozen=True)
class IssuedInvitation:
    invitation_id: UUID
    token: str = field(repr=False)
    expires_at: datetime


def _utc_now() -> datetime:
    return datetime.now(UTC)


def _active_conditions(
    now: datetime,
) -> tuple[ColumnElement[bool], ...]:
    return (
        Invitation.used_at.is_(None),
        Invitation.revoked_at.is_(None),
        Invitation.expires_at > now,
    )


def _lock_invitation(
    db: Session,
    condition: ColumnElement[bool],
) -> UUID:
    invitation_id = db.scalar(select(Invitation.id).where(condition).with_for_update())

    if invitation_id is None:
        raise InvitationUnavailableError("Invitation is unavailable.")

    return invitation_id


def create_invitation(
    db: Session,
) -> IssuedInvitation:
    token = generate_token()
    expires_at = _utc_now() + INVITATION_TTL

    invitation = Invitation(
        token_hash=hash_token(token),
        expires_at=expires_at,
    )

    db.add(invitation)
    db.flush()

    return IssuedInvitation(
        invitation_id=invitation.id,
        token=token,
        expires_at=expires_at,
    )


def validate_invitation(
    db: Session,
    token: str,
) -> bool:
    if not is_valid_token(token):
        return False

    invitation_id = db.scalar(
        select(Invitation.id).where(
            Invitation.token_hash == hash_token(token),
            *_active_conditions(_utc_now()),
        )
    )

    return invitation_id is not None


def consume_invitation(
    db: Session,
    token: str,
    user_id: UUID,
) -> UUID:
    if not is_valid_token(token):
        raise InvitationUnavailableError("Invitation is unavailable.")

    invitation_id = _lock_invitation(
        db,
        Invitation.token_hash == hash_token(token),
    )

    now = _utc_now()

    consumed_id = db.scalar(
        update(Invitation)
        .where(
            Invitation.id == invitation_id,
            *_active_conditions(now),
        )
        .values(
            used_at=now,
            used_by=user_id,
        )
        .returning(Invitation.id)
        .execution_options(synchronize_session="fetch")
    )

    if consumed_id is None:
        raise InvitationUnavailableError("Invitation is unavailable.")

    return consumed_id


def revoke_invitation(
    db: Session,
    invitation_id: UUID,
) -> UUID:
    locked_id = _lock_invitation(
        db,
        Invitation.id == invitation_id,
    )

    now = _utc_now()

    revoked_id = db.scalar(
        update(Invitation)
        .where(
            Invitation.id == locked_id,
            *_active_conditions(now),
        )
        .values(revoked_at=now)
        .returning(Invitation.id)
        .execution_options(synchronize_session="fetch")
    )

    if revoked_id is None:
        raise InvitationUnavailableError("Invitation is unavailable.")

    return revoked_id
