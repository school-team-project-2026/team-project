import unicodedata
from dataclasses import dataclass, field
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth.google_discovery import GOOGLE_ISSUER
from app.auth.google_id_token import VerifiedGoogleIdentity
from app.models import ExternalIdentity, User
from app.services.invitation_service import (
    InvitationUnavailableError,
    consume_invitation_by_id,
)
from app.services.session_service import (
    IssuedSession,
    create_session,
)

DEFAULT_DISPLAY_NAME = "Hobbixユーザー"
MAX_DISPLAY_NAME_LENGTH = 100

EXTERNAL_IDENTITY_CONSTRAINT = "uq_external_identities_issuer_subject"


class GoogleIdentityConflictError(Exception):
    """同一Googleアカウントの登録が競合した。"""


@dataclass(frozen=True)
class AuthenticationResult:
    user_id: UUID
    is_new_user: bool
    session: IssuedSession = field(repr=False)


def _normalize_display_name(
    display_name: str | None,
) -> str:
    if display_name is None:
        return DEFAULT_DISPLAY_NAME

    normalized = "".join(
        char for char in display_name if unicodedata.category(char) not in {"Cc", "Cs"}
    )

    normalized = normalized.strip()[:MAX_DISPLAY_NAME_LENGTH].strip()

    return normalized or DEFAULT_DISPLAY_NAME


def _find_existing_user_id(
    db: Session,
    identity: VerifiedGoogleIdentity,
) -> UUID | None:
    return db.scalar(
        select(ExternalIdentity.user_id).where(
            ExternalIdentity.issuer == identity.issuer,
            ExternalIdentity.subject == identity.subject,
        )
    )


def _is_external_identity_conflict(
    exc: IntegrityError,
) -> bool:
    original = exc.orig
    diagnostic = getattr(original, "diag", None)

    return (
        getattr(original, "sqlstate", None) == "23505"
        and getattr(
            diagnostic,
            "constraint_name",
            None,
        )
        == EXTERNAL_IDENTITY_CONSTRAINT
    )


def authenticate_google_user(
    db: Session,
    identity: VerifiedGoogleIdentity,
    *,
    invitation_id: UUID | None = None,
) -> AuthenticationResult:
    """検証済みGoogleユーザーの登録またはログインを行う。

    トランザクションは呼び出し元が管理する。
    例外発生時は必ず呼び出し元でRollbackする。

    identityとinvitation_idには、サーバー側で
    検証された情報だけを使用する。
    """

    if identity.issuer != GOOGLE_ISSUER:
        raise ValueError("Unexpected Google issuer.")

    existing_user_id = _find_existing_user_id(
        db,
        identity,
    )

    if existing_user_id is not None:
        issued_session = create_session(
            db,
            existing_user_id,
        )

        return AuthenticationResult(
            user_id=existing_user_id,
            is_new_user=False,
            session=issued_session,
        )

    if invitation_id is None:
        raise InvitationUnavailableError("Invitation is unavailable.")

    user = User(
        display_name=_normalize_display_name(
            identity.display_name,
        ),
        is_active=True,
    )

    db.add(user)
    db.flush()

    external_identity = ExternalIdentity(
        user_id=user.id,
        issuer=identity.issuer,
        subject=identity.subject,
    )

    db.add(external_identity)

    try:
        db.flush()

    except IntegrityError as exc:
        if _is_external_identity_conflict(exc):
            raise GoogleIdentityConflictError(
                "Google account registration conflict."
            ) from None

        raise

    consume_invitation_by_id(
        db,
        invitation_id,
        user.id,
    )

    issued_session = create_session(
        db,
        user.id,
    )

    return AuthenticationResult(
        user_id=user.id,
        is_new_user=True,
        session=issued_session,
    )
