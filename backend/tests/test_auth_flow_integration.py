import base64
import hashlib
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import Mock
from urllib.parse import parse_qs, urlparse
from uuid import UUID

import pytest
from conftest import TestingSessionLocal
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import func, select

from app.core.auth_http import (
    CSRF_HEADER_NAME,
    CSRF_HEADER_VALUE,
    OIDC_FLOW_COOKIE_NAME,
    SESSION_COOKIE_NAME,
)
from app.core.config import settings
from app.core.tokens import generate_token, hash_token
from app.models import (
    ExternalIdentity,
    Invitation,
    OIDCFlow,
    User,
    UserSession,
)
from app.routers import auth as auth_router

GOOGLE_ISSUER = "https://accounts.google.com"
GOOGLE_SUBJECT = "integration-google-subject"
DISPLAY_NAME = "Integration User"


@pytest.fixture(autouse=True)
def fake_google(monkeypatch):
    monkeypatch.setattr(
        settings,
        "google_client_id",
        "test-client-id",
    )
    monkeypatch.setattr(
        settings,
        "google_client_secret",
        SecretStr("test-client-secret"),
    )
    monkeypatch.setattr(
        settings,
        "auth_cookie_secure",
        False,
    )

    exchange = Mock(
        return_value=SimpleNamespace(
            id_token="integration-id-token",
        ),
    )

    fetch_keys = Mock(
        return_value={"keys": []},
    )

    verify = Mock(
        return_value=SimpleNamespace(
            issuer=GOOGLE_ISSUER,
            subject=GOOGLE_SUBJECT,
            display_name=DISPLAY_NAME,
        ),
    )

    monkeypatch.setattr(
        auth_router,
        "exchange_authorization_code",
        exchange,
    )
    monkeypatch.setattr(
        auth_router,
        "fetch_google_signing_keys",
        fetch_keys,
    )
    monkeypatch.setattr(
        auth_router,
        "verify_google_id_token",
        verify,
    )


def csrf_headers() -> dict[str, str]:
    return {
        "Origin": settings.frontend_origin,
        CSRF_HEADER_NAME: CSRF_HEADER_VALUE,
    }


def create_invitation() -> tuple[UUID, str]:
    token = generate_token()

    with TestingSessionLocal.begin() as db:
        invitation = Invitation(
            token_hash=hash_token(token),
            expires_at=(datetime.now(UTC) + timedelta(hours=1)),
        )

        db.add(invitation)
        db.flush()

        return invitation.id, token


def start_google(
    client: TestClient,
    invitation_token: str | None = None,
) -> dict[str, list[str]]:
    payload = {}

    if invitation_token is not None:
        payload["invitation_token"] = invitation_token

    response = client.post(
        "/auth/google/start",
        json=payload,
        headers=csrf_headers(),
    )

    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"

    authorization_url = response.json()["authorization_url"]

    return parse_qs(
        urlparse(authorization_url).query,
    )


def callback(
    client: TestClient,
    state: str,
    headers: dict[str, str] | None = None,
):
    return client.get(
        "/auth/google/callback",
        params={
            "state": state,
            "code": "integration-authorization-code",
        },
        headers=headers,
        follow_redirects=False,
    )


def assert_redirect(response, result: str) -> None:
    assert response.status_code == 303
    assert response.headers["location"] == (
        f"{settings.frontend_origin}/?auth={result}"
    )
    assert response.headers["cache-control"] == "no-store"


def count_users() -> int:
    with TestingSessionLocal() as db:
        return db.scalar(
            select(func.count()).select_from(User),
        )


def register_user(client: TestClient) -> tuple[UUID, str]:
    _, invitation_token = create_invitation()

    authorization = start_google(
        client,
        invitation_token,
    )

    response = callback(
        client,
        authorization["state"][0],
    )

    assert_redirect(response, "success")

    session_token = client.cookies.get(
        SESSION_COOKIE_NAME,
    )

    assert session_token is not None

    me = client.get("/auth/me")

    assert me.status_code == 200

    return UUID(me.json()["id"]), session_token


def test_invited_registration_full_flow(
    client: TestClient,
) -> None:
    assert client.get("/auth/me").status_code == 401

    invitation_id, invitation_token = create_invitation()

    authorization = start_google(
        client,
        invitation_token,
    )

    state = authorization["state"][0]
    nonce = authorization["nonce"][0]

    browser_token = client.cookies.get(
        OIDC_FLOW_COOKIE_NAME,
    )

    assert browser_token is not None
    assert authorization["code_challenge_method"] == ["S256"]

    with TestingSessionLocal() as db:
        flow = db.scalar(
            select(OIDCFlow).where(
                OIDCFlow.state_hash == hash_token(state),
            )
        )

        assert flow is not None
        assert flow.browser_token_hash == hash_token(
            browser_token,
        )
        assert flow.nonce == nonce
        assert flow.invitation_id == invitation_id

        challenge = (
            base64.urlsafe_b64encode(
                hashlib.sha256(
                    flow.code_verifier.encode("ascii"),
                ).digest(),
            )
            .rstrip(b"=")
            .decode("ascii")
        )

        assert authorization["code_challenge"] == [
            challenge,
        ]

    response = callback(client, state)

    assert_redirect(response, "success")

    assert (
        client.cookies.get(
            OIDC_FLOW_COOKIE_NAME,
        )
        is None
    )

    session_token = client.cookies.get(
        SESSION_COOKIE_NAME,
    )

    assert session_token is not None

    auth_router.verify_google_id_token.assert_called_once()

    assert (
        auth_router.verify_google_id_token.call_args.kwargs["expected_nonce"] == nonce
    )

    me = client.get("/auth/me")

    assert me.status_code == 200

    user_id = UUID(me.json()["id"])

    assert me.json() == {
        "id": str(user_id),
        "display_name": DISPLAY_NAME,
    }

    with TestingSessionLocal() as db:
        user = db.get(User, user_id)
        invitation = db.get(
            Invitation,
            invitation_id,
        )

        identity = db.scalar(
            select(ExternalIdentity).where(
                ExternalIdentity.user_id == user_id,
            )
        )

        session = db.scalar(
            select(UserSession).where(
                UserSession.token_hash == hash_token(session_token),
            )
        )

        assert user is not None
        assert invitation is not None
        assert identity is not None
        assert session is not None

        assert identity.issuer == GOOGLE_ISSUER
        assert identity.subject == GOOGLE_SUBJECT
        assert invitation.used_at is not None
        assert invitation.used_by == user_id
        assert session.user_id == user_id

        session_id = session.id

        consumed_flow = db.scalar(
            select(OIDCFlow).where(
                OIDCFlow.state_hash == hash_token(state),
            )
        )

        assert consumed_flow is None

    logout = client.post(
        "/auth/logout",
        headers=csrf_headers(),
    )

    assert logout.status_code == 204

    assert (
        client.cookies.get(
            SESSION_COOKIE_NAME,
        )
        is None
    )

    assert client.get("/auth/me").status_code == 401

    with TestingSessionLocal() as db:
        session = db.get(
            UserSession,
            session_id,
        )

        assert session is not None
        assert session.revoked_at is not None

    # 削除前のCookieを再利用しても認証できない
    replay = client.get(
        "/auth/me",
        headers={
            "Cookie": (f"{SESSION_COOKIE_NAME}={session_token}"),
        },
    )

    assert replay.status_code == 401


def test_existing_user_login_without_invitation(
    client: TestClient,
) -> None:
    first_user_id, first_token = register_user(client)

    logout = client.post(
        "/auth/logout",
        headers=csrf_headers(),
    )

    assert logout.status_code == 204

    authorization = start_google(client)

    response = callback(
        client,
        authorization["state"][0],
    )

    assert_redirect(response, "success")

    second_token = client.cookies.get(
        SESSION_COOKIE_NAME,
    )

    assert second_token is not None
    assert second_token != first_token

    me = client.get("/auth/me")

    assert me.status_code == 200
    assert me.json()["id"] == str(first_user_id)

    assert count_users() == 1


def test_new_user_requires_invitation(
    client: TestClient,
) -> None:
    authorization = start_google(client)

    response = callback(
        client,
        authorization["state"][0],
    )

    assert_redirect(
        response,
        "invitation_unavailable",
    )

    assert count_users() == 0

    assert (
        client.cookies.get(
            SESSION_COOKIE_NAME,
        )
        is None
    )

    assert client.get("/auth/me").status_code == 401

    with TestingSessionLocal() as db:
        assert (
            db.scalar(
                select(func.count()).select_from(
                    ExternalIdentity,
                )
            )
            == 0
        )

        assert (
            db.scalar(
                select(func.count()).select_from(
                    UserSession,
                )
            )
            == 0
        )


def test_invitation_revoked_during_google_flow(
    client: TestClient,
) -> None:
    invitation_id, invitation_token = create_invitation()

    authorization = start_google(
        client,
        invitation_token,
    )

    with TestingSessionLocal.begin() as db:
        invitation = db.get(
            Invitation,
            invitation_id,
        )

        assert invitation is not None

        invitation.revoked_at = datetime.now(UTC)

    response = callback(
        client,
        authorization["state"][0],
    )

    assert_redirect(
        response,
        "invitation_unavailable",
    )

    assert count_users() == 0

    assert (
        client.cookies.get(
            SESSION_COOKIE_NAME,
        )
        is None
    )

    with TestingSessionLocal() as db:
        invitation = db.get(
            Invitation,
            invitation_id,
        )

        assert invitation is not None
        assert invitation.revoked_at is not None
        assert invitation.used_at is None
        assert invitation.used_by is None


def test_callback_rejects_wrong_browser_cookie(
    client: TestClient,
) -> None:
    _, invitation_token = create_invitation()

    authorization = start_google(
        client,
        invitation_token,
    )

    state = authorization["state"][0]

    response = callback(
        client,
        state,
        headers={
            "Cookie": (f"{OIDC_FLOW_COOKIE_NAME}={generate_token()}"),
        },
    )

    assert_redirect(response, "invalid_flow")

    auth_router.exchange_authorization_code.assert_not_called()

    assert count_users() == 0

    # 正しいブラウザからのCallbackは引き続き成功する
    valid_response = callback(client, state)

    assert_redirect(valid_response, "success")

    assert count_users() == 1


def test_callback_cannot_be_replayed(
    client: TestClient,
) -> None:
    _, invitation_token = create_invitation()

    authorization = start_google(
        client,
        invitation_token,
    )

    state = authorization["state"][0]

    original_cookie = client.cookies.get(
        OIDC_FLOW_COOKIE_NAME,
    )

    assert original_cookie is not None

    response = callback(client, state)

    assert_redirect(response, "success")

    replay = callback(
        client,
        state,
        headers={
            "Cookie": (f"{OIDC_FLOW_COOKIE_NAME}={original_cookie}"),
        },
    )

    assert_redirect(replay, "invalid_flow")

    auth_router.exchange_authorization_code.assert_called_once()

    assert count_users() == 1

    with TestingSessionLocal() as db:
        assert (
            db.scalar(
                select(func.count()).select_from(
                    UserSession,
                )
            )
            == 1
        )


@pytest.mark.parametrize(
    "allowed",
    [True, False],
    ids=["trusted-origin", "untrusted-origin"],
)
def test_auth_cors_preflight(
    client: TestClient,
    allowed: bool,
) -> None:
    origin = settings.frontend_origin if allowed else "https://untrusted.example"

    response = client.options(
        "/auth/logout",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": (f"content-type,{CSRF_HEADER_NAME}"),
        },
    )

    if allowed:
        assert response.status_code == 200

        assert response.headers["access-control-allow-origin"] == origin

        assert response.headers["access-control-allow-credentials"] == "true"

    else:
        assert response.status_code == 400

        assert "access-control-allow-origin" not in response.headers
