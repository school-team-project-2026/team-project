from collections.abc import Generator
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import Session

from app.core.tokens import (
    generate_token,
    hash_token,
    is_valid_token,
)
from app.db.base import Base
from app.models import Invitation, OIDCFlow
from app.services import oidc_flow_service as service

NOW = datetime(2026, 12, 3, tzinfo=UTC)


@pytest.fixture
def db(
    monkeypatch: pytest.MonkeyPatch,
) -> Generator[Session]:
    monkeypatch.setattr(
        service,
        "_utc_now",
        lambda: NOW,
    )

    engine = create_engine("sqlite://")

    try:
        with engine.connect() as connection:
            connection.execute(text("PRAGMA foreign_keys=ON"))

            Base.metadata.create_all(connection)
            connection.commit()

            with Session(bind=connection) as session:
                yield session

    finally:
        engine.dispose()


def make_invitation(db: Session) -> Invitation:
    invitation = Invitation(
        token_hash=hash_token(generate_token()),
        expires_at=NOW + timedelta(days=7),
    )

    db.add(invitation)
    db.flush()

    return invitation


def test_create_oidc_flow(db: Session) -> None:
    browser_token = generate_token()

    issued = service.create_oidc_flow(
        db,
        browser_token,
    )

    flow = db.get(OIDCFlow, issued.flow_id)

    assert flow is not None
    assert flow.provider == "google"

    assert is_valid_token(issued.state)
    assert is_valid_token(issued.nonce)
    assert is_valid_token(issued.code_verifier)

    assert (
        len(
            {
                issued.state,
                issued.nonce,
                issued.code_verifier,
            }
        )
        == 3
    )

    assert flow.state_hash == hash_token(issued.state)

    assert flow.browser_token_hash == hash_token(browser_token)

    assert flow.nonce == issued.nonce
    assert flow.code_verifier == issued.code_verifier
    assert flow.invitation_id is None

    assert issued.expires_at == (NOW + timedelta(minutes=10))

    for secret in (
        issued.state,
        issued.nonce,
        issued.code_verifier,
    ):
        assert secret not in repr(issued)


def test_create_rejects_invalid_browser_token(
    db: Session,
) -> None:
    with pytest.raises(service.OIDCFlowUnavailableError):
        service.create_oidc_flow(
            db,
            "invalid",
        )


def test_consume_loaded_oidc_flow(
    db: Session,
) -> None:
    browser_token = generate_token()

    invitation = make_invitation(db)
    invitation_id = invitation.id

    issued = service.create_oidc_flow(
        db,
        browser_token,
        invitation_id=invitation_id,
    )

    db.commit()
    db.expunge_all()

    loaded = db.get(OIDCFlow, issued.flow_id)
    assert loaded is not None

    consumed = service.consume_oidc_flow(
        db,
        issued.state,
        browser_token,
    )

    assert consumed.nonce == issued.nonce

    assert consumed.code_verifier == (issued.code_verifier)

    assert consumed.invitation_id == invitation_id

    assert inspect(loaded).deleted
    assert db.get(OIDCFlow, issued.flow_id) is None

    assert consumed.nonce not in repr(consumed)

    assert consumed.code_verifier not in repr(consumed)

    # OIDC Flowの消費だけでは招待を消費しない
    invitation = db.get(Invitation, invitation_id)

    assert invitation is not None
    assert invitation.used_at is None

    db.commit()

    # 消費済みのstateは再利用できない
    with pytest.raises(service.OIDCFlowUnavailableError):
        service.consume_oidc_flow(
            db,
            issued.state,
            browser_token,
        )


@pytest.mark.parametrize(
    "case",
    [
        "wrong_state",
        "wrong_browser",
        "malformed_state",
        "malformed_browser",
    ],
)
def test_invalid_callback_does_not_consume_flow(
    db: Session,
    monkeypatch: pytest.MonkeyPatch,
    case: str,
) -> None:
    browser_token = generate_token()

    issued = service.create_oidc_flow(
        db,
        browser_token,
    )

    state = issued.state
    callback_browser = browser_token

    match case:
        case "wrong_state":
            state = generate_token()

        case "wrong_browser":
            callback_browser = generate_token()

        case "malformed_state":
            state = "invalid"

        case "malformed_browser":
            callback_browser = "invalid"

    def unexpected_call(*args, **kwargs):
        pytest.fail(
            "Malformed token must be rejected before hashing or database lookup."
        )

    with monkeypatch.context() as patch:
        if case.startswith("malformed"):
            patch.setattr(
                service,
                "hash_token",
                unexpected_call,
            )
            patch.setattr(
                db,
                "scalar",
                unexpected_call,
            )

        with pytest.raises(service.OIDCFlowUnavailableError):
            service.consume_oidc_flow(
                db,
                state,
                callback_browser,
            )

    # 不正なCallbackによって正規Flowは失われない
    assert (
        db.get(
            OIDCFlow,
            issued.flow_id,
        )
        is not None
    )

    consumed = service.consume_oidc_flow(
        db,
        issued.state,
        browser_token,
    )

    assert consumed.nonce == issued.nonce


def test_other_provider_flow_is_rejected(
    db: Session,
) -> None:
    browser_token = generate_token()

    issued = service.create_oidc_flow(
        db,
        browser_token,
    )

    flow = db.get(OIDCFlow, issued.flow_id)
    assert flow is not None

    flow.provider = "other"
    db.flush()

    with pytest.raises(service.OIDCFlowUnavailableError):
        service.consume_oidc_flow(
            db,
            issued.state,
            browser_token,
        )

    assert (
        db.get(
            OIDCFlow,
            issued.flow_id,
        )
        is not None
    )


@pytest.mark.parametrize(
    "elapsed",
    [
        timedelta(minutes=10),
        timedelta(minutes=11),
    ],
)
def test_expired_flow_is_rejected(
    db: Session,
    monkeypatch: pytest.MonkeyPatch,
    elapsed: timedelta,
) -> None:
    browser_token = generate_token()

    issued = service.create_oidc_flow(
        db,
        browser_token,
    )

    monkeypatch.setattr(
        service,
        "_utc_now",
        lambda: NOW + elapsed,
    )

    with pytest.raises(service.OIDCFlowUnavailableError):
        service.consume_oidc_flow(
            db,
            issued.state,
            browser_token,
        )

    assert (
        db.get(
            OIDCFlow,
            issued.flow_id,
        )
        is not None
    )


def test_create_oidc_flow_can_rollback(
    db: Session,
) -> None:
    issued = service.create_oidc_flow(
        db,
        generate_token(),
    )

    db.rollback()

    assert (
        db.get(
            OIDCFlow,
            issued.flow_id,
        )
        is None
    )


def test_consume_oidc_flow_can_rollback(
    db: Session,
) -> None:
    browser_token = generate_token()

    issued = service.create_oidc_flow(
        db,
        browser_token,
    )

    db.commit()

    service.consume_oidc_flow(
        db,
        issued.state,
        browser_token,
    )

    db.rollback()

    assert (
        db.get(
            OIDCFlow,
            issued.flow_id,
        )
        is not None
    )

    consumed = service.consume_oidc_flow(
        db,
        issued.state,
        browser_token,
    )

    assert consumed.nonce == issued.nonce


def test_cleanup_only_deletes_expired_flows(
    db: Session,
) -> None:
    browser_token = generate_token()

    expired = service.create_oidc_flow(
        db,
        browser_token,
    )

    boundary = service.create_oidc_flow(
        db,
        browser_token,
    )

    active = service.create_oidc_flow(
        db,
        browser_token,
    )

    expired_flow = db.get(
        OIDCFlow,
        expired.flow_id,
    )

    boundary_flow = db.get(
        OIDCFlow,
        boundary.flow_id,
    )

    assert expired_flow is not None
    assert boundary_flow is not None

    expired_flow.expires_at = NOW - timedelta(minutes=1)

    boundary_flow.expires_at = NOW

    db.flush()

    deleted_count = service.cleanup_expired_flows(
        db,
    )

    assert deleted_count == 2

    assert inspect(expired_flow).deleted
    assert inspect(boundary_flow).deleted

    assert (
        db.get(
            OIDCFlow,
            expired.flow_id,
        )
        is None
    )

    assert (
        db.get(
            OIDCFlow,
            boundary.flow_id,
        )
        is None
    )

    assert (
        db.get(
            OIDCFlow,
            active.flow_id,
        )
        is not None
    )
