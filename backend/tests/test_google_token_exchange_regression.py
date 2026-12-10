from unittest.mock import Mock
from urllib.parse import parse_qs, urlparse

import httpx2
import pytest
from conftest import TestingSessionLocal
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import func, select

from app.auth import google_oidc
from app.auth.google_oidc import GoogleTokenExchangeError
from app.core.auth_http import (
    CSRF_HEADER_NAME,
    CSRF_HEADER_VALUE,
    OIDC_FLOW_COOKIE_NAME,
    SESSION_COOKIE_NAME,
)
from app.core.config import settings
from app.core.tokens import generate_token, hash_token
from app.models import OIDCFlow, User, UserSession
from app.routers import auth as auth_router
from app.services.oidc_flow_service import ConsumedOIDCFlow


@pytest.fixture(autouse=True)
def configure_google(monkeypatch):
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


def install_invalid_token_response(
    monkeypatch,
    expires_in,
    *,
    overflow: bool = False,
) -> None:
    def handler(request):
        assert request.method == "POST"
        assert str(request.url) == (google_oidc.GOOGLE_TOKEN_ENDPOINT)

        if overflow:
            return httpx2.Response(
                200,
                headers={
                    "Content-Type": "application/json",
                },
                content=(
                    b"{"
                    b'"access_token":"test-access-token",'
                    b'"token_type":"Bearer",'
                    b'"id_token":"test-id-token",'
                    b'"expires_in":1e309'
                    b"}"
                ),
            )

        return httpx2.Response(
            200,
            json={
                "access_token": "test-access-token",
                "token_type": "Bearer",
                "id_token": "test-id-token",
                "expires_in": expires_in,
            },
        )

    original_client = google_oidc.OAuth2Client

    def build_client(*args, **kwargs):
        kwargs["transport"] = httpx2.MockTransport(
            handler,
        )

        return original_client(*args, **kwargs)

    monkeypatch.setattr(
        google_oidc,
        "OAuth2Client",
        build_client,
    )


@pytest.mark.parametrize(
    "expires_in",
    [
        {"unexpected": "value"},
        ["unexpected"],
    ],
    ids=[
        "object",
        "array",
    ],
)
def test_invalid_token_expiry_is_exchange_error(
    monkeypatch,
    expires_in,
) -> None:
    install_invalid_token_response(
        monkeypatch,
        expires_in,
    )

    flow = ConsumedOIDCFlow(
        nonce=generate_token(),
        code_verifier=generate_token(),
        invitation_id=None,
    )

    with pytest.raises(GoogleTokenExchangeError):
        google_oidc.exchange_authorization_code(
            "test-authorization-code",
            flow,
        )


@pytest.mark.parametrize(
    "overflow",
    [False, True],
    ids=["invalid-type", "overflow"],
)
def test_callback_handles_invalid_token_response(
    client: TestClient,
    monkeypatch,
    overflow: bool,
) -> None:
    install_invalid_token_response(
        monkeypatch,
        {"unexpected": "value"},
        overflow=overflow,
    )

    fetch_keys = Mock(
        side_effect=AssertionError(
            "Signing keys must not be fetched",
        ),
    )

    monkeypatch.setattr(
        auth_router,
        "fetch_google_signing_keys",
        fetch_keys,
    )

    start = client.post(
        "/auth/google/start",
        json={},
        headers={
            "Origin": settings.frontend_origin,
            CSRF_HEADER_NAME: CSRF_HEADER_VALUE,
        },
    )

    assert start.status_code == 200

    authorization = parse_qs(
        urlparse(
            start.json()["authorization_url"],
        ).query,
    )

    state = authorization["state"][0]

    assert (
        client.cookies.get(
            OIDC_FLOW_COOKIE_NAME,
        )
        is not None
    )

    response = client.get(
        "/auth/google/callback",
        params={
            "state": state,
            "code": "test-authorization-code",
        },
        follow_redirects=False,
    )

    assert response.status_code == 303

    assert response.headers["location"] == (f"{settings.frontend_origin}/?auth=failed")

    assert (
        client.cookies.get(
            OIDC_FLOW_COOKIE_NAME,
        )
        is None
    )

    assert (
        client.cookies.get(
            SESSION_COOKIE_NAME,
        )
        is None
    )

    assert response.headers["cache-control"] == "no-store"

    fetch_keys.assert_not_called()

    with TestingSessionLocal() as db:
        flow = db.scalar(
            select(OIDCFlow).where(
                OIDCFlow.state_hash == hash_token(state),
            )
        )

        assert flow is None

        assert (
            db.scalar(
                select(func.count()).select_from(User),
            )
            == 0
        )

        assert (
            db.scalar(
                select(func.count()).select_from(UserSession),
            )
            == 0
        )
