from unittest.mock import Mock
from urllib.parse import parse_qs, urlparse

import pytest
from conftest import TestingSessionLocal
from fastapi import Request
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import select

from app.core.auth_http import (
    CSRF_HEADER_NAME,
    CSRF_HEADER_VALUE,
    OIDC_FLOW_COOKIE_NAME,
    SESSION_COOKIE_NAME,
    AmbiguousAuthCookieError,
    get_auth_cookie,
)
from app.core.config import settings
from app.core.tokens import generate_token, hash_token
from app.models import OIDCFlow, User, UserSession
from app.routers import auth as auth_router
from app.services.session_service import (
    IssuedSession,
    create_session,
)

DUPLICATE_MODES = [
    "same",
    "first-second",
    "second-first",
]


def duplicate_cookie_header(
    name: str,
    first: str,
    second: str,
    mode: str,
) -> str:
    if mode == "same":
        second = first

    elif mode == "second-first":
        first, second = second, first

    return f"{name}={first}; {name}={second}"


def make_sessions() -> tuple[IssuedSession, IssuedSession]:
    with TestingSessionLocal.begin() as db:
        user = User(display_name="Test User")

        db.add(user)
        db.flush()

        first = create_session(db, user.id)
        second = create_session(db, user.id)

        return first, second


@pytest.mark.parametrize("mode", DUPLICATE_MODES)
def test_me_endpoint_rejects_duplicate_cookie(
    client: TestClient,
    mode: str,
) -> None:
    first, second = make_sessions()

    with TestingSessionLocal() as db:
        first_stored = db.get(
            UserSession,
            first.session_id,
        )
        second_stored = db.get(
            UserSession,
            second.session_id,
        )

        assert first_stored is not None
        assert second_stored is not None

        first_last_seen = first_stored.last_seen_at
        second_last_seen = second_stored.last_seen_at

    response = client.get(
        "/auth/me",
        headers={
            "Cookie": duplicate_cookie_header(
                SESSION_COOKIE_NAME,
                first.token,
                second.token,
                mode,
            ),
        },
    )

    assert response.status_code == 401
    assert "set-cookie" not in response.headers
    assert response.headers["cache-control"] == "no-store"

    with TestingSessionLocal() as db:
        first_stored = db.get(
            UserSession,
            first.session_id,
        )
        second_stored = db.get(
            UserSession,
            second.session_id,
        )

        assert first_stored is not None
        assert second_stored is not None

        assert first_stored.last_seen_at == first_last_seen
        assert second_stored.last_seen_at == second_last_seen


@pytest.mark.parametrize("mode", DUPLICATE_MODES)
def test_logout_endpoint_rejects_duplicate_cookie(
    client: TestClient,
    mode: str,
) -> None:
    first, second = make_sessions()

    response = client.post(
        "/auth/logout",
        headers={
            "Origin": settings.frontend_origin,
            CSRF_HEADER_NAME: CSRF_HEADER_VALUE,
            "Cookie": duplicate_cookie_header(
                SESSION_COOKIE_NAME,
                first.token,
                second.token,
                mode,
            ),
        },
    )

    assert response.status_code == 400
    assert "set-cookie" not in response.headers
    assert response.headers["cache-control"] == "no-store"

    with TestingSessionLocal() as db:
        first_stored = db.get(
            UserSession,
            first.session_id,
        )
        second_stored = db.get(
            UserSession,
            second.session_id,
        )

        assert first_stored is not None
        assert second_stored is not None

        assert first_stored.revoked_at is None
        assert second_stored.revoked_at is None


@pytest.mark.parametrize("mode", DUPLICATE_MODES)
def test_callback_endpoint_rejects_duplicate_cookie(
    client: TestClient,
    monkeypatch,
    mode: str,
) -> None:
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
        side_effect=AssertionError(
            "Google token exchange must not be called",
        ),
    )

    monkeypatch.setattr(
        auth_router,
        "exchange_authorization_code",
        exchange,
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

    browser_token = client.cookies.get(
        OIDC_FLOW_COOKIE_NAME,
    )

    assert browser_token is not None

    response = client.get(
        "/auth/google/callback",
        params={
            "state": state,
            "code": "test-authorization-code",
        },
        headers={
            "Cookie": duplicate_cookie_header(
                OIDC_FLOW_COOKIE_NAME,
                browser_token,
                generate_token(),
                mode,
            ),
        },
        follow_redirects=False,
    )

    assert response.status_code == 303

    assert response.headers["location"] == (
        f"{settings.frontend_origin}/?auth=invalid_flow"
    )

    assert "set-cookie" not in response.headers

    exchange.assert_not_called()

    with TestingSessionLocal() as db:
        flow = db.scalar(
            select(OIDCFlow).where(
                OIDCFlow.state_hash == hash_token(state),
            )
        )

        assert flow is not None


def make_request(
    cookie_headers: list[bytes],
) -> Request:
    return Request(
        {
            "type": "http",
            "headers": [(b"cookie", value) for value in cookie_headers],
        }
    )


def test_cookie_split_across_multiple_headers() -> None:
    request = make_request(
        [
            b"hobbix_session=first-token",
            b"hobbix_session=second-token",
        ]
    )

    with pytest.raises(AmbiguousAuthCookieError):
        get_auth_cookie(
            request,
            SESSION_COOKIE_NAME,
        )


def test_unrelated_duplicate_cookies_are_ignored() -> None:
    request = make_request(
        [
            b"theme=light; theme=dark; hobbix_session=test-token",
        ]
    )

    assert (
        get_auth_cookie(
            request,
            SESSION_COOKIE_NAME,
        )
        == "test-token"
    )


def test_single_quoted_cookie_is_supported() -> None:
    request = make_request(
        [
            b'hobbix_session="test-token"',
        ]
    )

    assert (
        get_auth_cookie(
            request,
            SESSION_COOKIE_NAME,
        )
        == "test-token"
    )


def test_missing_auth_cookie_returns_none() -> None:
    request = make_request(
        [
            b"theme=light",
        ]
    )

    assert (
        get_auth_cookie(
            request,
            SESSION_COOKIE_NAME,
        )
        is None
    )
