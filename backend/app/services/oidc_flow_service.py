from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.tokens import (
    generate_token,
    hash_token,
    is_valid_token,
)
from app.models import OIDCFlow

OIDC_FLOW_TTL = timedelta(minutes=10)
OIDC_PROVIDER = "google"


class OIDCFlowUnavailableError(Exception):
    """認証フローを利用できない場合の例外。"""


@dataclass(frozen=True)
class CreatedOIDCFlow:
    flow_id: UUID
    state: str = field(repr=False)
    nonce: str = field(repr=False)
    code_verifier: str = field(repr=False)
    expires_at: datetime


@dataclass(frozen=True)
class ConsumedOIDCFlow:
    nonce: str = field(repr=False)
    code_verifier: str = field(repr=False)
    invitation_id: UUID | None


def _utc_now() -> datetime:
    return datetime.now(UTC)


def create_oidc_flow(
    db: Session,
    browser_token: str,
    *,
    invitation_id: UUID | None = None,
) -> CreatedOIDCFlow:
    """Google認証用の一時フローを発行する。

    invitation_idには、サーバー側で検証済みの
    招待IDのみを指定する。
    """
    if not is_valid_token(browser_token):
        raise OIDCFlowUnavailableError("OIDC flow is unavailable.")

    state = generate_token()
    nonce = generate_token()
    code_verifier = generate_token()

    expires_at = _utc_now() + OIDC_FLOW_TTL

    flow = OIDCFlow(
        provider=OIDC_PROVIDER,
        state_hash=hash_token(state),
        browser_token_hash=hash_token(browser_token),
        nonce=nonce,
        code_verifier=code_verifier,
        invitation_id=invitation_id,
        expires_at=expires_at,
    )

    db.add(flow)
    db.flush()

    return CreatedOIDCFlow(
        flow_id=flow.id,
        state=state,
        nonce=nonce,
        code_verifier=code_verifier,
        expires_at=expires_at,
    )


def consume_oidc_flow(
    db: Session,
    state: str,
    browser_token: str,
) -> ConsumedOIDCFlow:
    """認証フローを検証し、一回限り消費する。"""
    if not (is_valid_token(state) and is_valid_token(browser_token)):
        raise OIDCFlowUnavailableError("OIDC flow is unavailable.")

    flow_id = db.scalar(
        select(OIDCFlow.id)
        .where(
            OIDCFlow.provider == OIDC_PROVIDER,
            OIDCFlow.state_hash == hash_token(state),
            OIDCFlow.browser_token_hash == hash_token(browser_token),
        )
        .with_for_update()
    )

    if flow_id is None:
        raise OIDCFlowUnavailableError("OIDC flow is unavailable.")

    now = _utc_now()

    row = db.execute(
        delete(OIDCFlow)
        .where(
            OIDCFlow.id == flow_id,
            OIDCFlow.expires_at > now,
        )
        .returning(
            OIDCFlow.nonce,
            OIDCFlow.code_verifier,
            OIDCFlow.invitation_id,
        )
        .execution_options(
            synchronize_session="fetch",
        )
    ).one_or_none()

    if row is None:
        raise OIDCFlowUnavailableError("OIDC flow is unavailable.")

    nonce, code_verifier, invitation_id = row

    return ConsumedOIDCFlow(
        nonce=nonce,
        code_verifier=code_verifier,
        invitation_id=invitation_id,
    )


def cleanup_expired_flows(db: Session) -> int:
    """期限切れのOIDC Flowを削除する。"""
    deleted_ids = db.scalars(
        delete(OIDCFlow)
        .where(
            OIDCFlow.expires_at <= _utc_now(),
        )
        .returning(OIDCFlow.id)
        .execution_options(
            synchronize_session="fetch",
        )
    ).all()

    return len(deleted_ids)
