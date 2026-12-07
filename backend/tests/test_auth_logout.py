from http.cookies import SimpleCookie
from uuid import UUID

import pytest
from conftest import TestingSessionLocal
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.core.auth_http import (
    CSRF_HEADER_NAME,
    CSRF_HEADER_VALUE,
    SESSION_COOKIE_NAME,
    SESSION_COOKIE_PATH,
)
from app.core.config import settings
from app.core.tokens import generate_token
from app.models import User, UserSession
from app.routers import auth as auth_router
from app.services.session_service import (
    IssuedSession,
    create_session,
    revoke_session,
)


def make_sessions() -> tuple[IssuedSession, IssuedSession]:
    with TestingSessionLocal.begin() as db:
        user = User(display_name="Hobbix User")

        db.add(user)
        db.flush()

        first = create_session(db, user.id)
        second = create_session(db, user.id)

        return first, second


def logout_headers(
    token: str | None = None,
) -> dict[str, str]:
    headers = {
        "Origin": settings.frontend_origin,
        CSRF_HEADER_NAME: CSRF_HEADER_VALUE,
    }

    if token is not None:
        headers["Cookie"] = f"{SESSION_COOKIE_NAME}={token}"

    return headers


def get_revoked_at(session_id: UUID):
    with TestingSessionLocal() as db:
        stored = db.get(UserSession, session_id)

        assert stored is not None

        return stored.revoked_at


def assert_cookie_deleted(response) -> None:
    cookies = SimpleCookie()
    cookies.load(response.headers["set-cookie"])

    assert SESSION_COOKIE_NAME in cookies

    cookie = cookies[SESSION_COOKIE_NAME]

    assert cookie.value == ""
    assert cookie["max-age"] == "0"
    assert cookie["path"] == SESSION_COOKIE_PATH


def assert_logout_success(response) -> None:
    assert response.status_code == 204
    assert response.content == b""

    assert response.headers["cache-control"] == "no-store"

    assert response.headers["referrer-policy"] == "no-referrer"

    assert_cookie_deleted(response)


def test_logout_revokes_only_current_session(
    client: TestClient,
) -> None:
    first, second = make_sessions()

    response = client.post(
        "/auth/logout",
        headers=logout_headers(first.token),
    )

    assert_logout_success(response)

    assert get_revoked_at(first.session_id) is not None
    assert get_revoked_at(second.session_id) is None

    revoked_response = client.get(
        "/auth/me",
        headers={
            "Cookie": (f"{SESSION_COOKIE_NAME}={first.token}"),
        },
    )

    active_response = client.get(
        "/auth/me",
        headers={
            "Cookie": (f"{SESSION_COOKIE_NAME}={second.token}"),
        },
    )

    assert revoked_response.status_code == 401
    assert active_response.status_code == 200


@pytest.mark.parametrize(
    "token",
    [
        None,
        "invalid-token",
        generate_token(),
    ],
    ids=[
        "missing",
        "invalid-format",
        "unknown",
    ],
)
def test_logout_without_valid_session(
    client: TestClient,
    token: str | None,
) -> None:
    response = client.post(
        "/auth/logout",
        headers=logout_headers(token),
    )

    assert_logout_success(response)


def test_logout_is_idempotent(
    client: TestClient,
) -> None:
    first, second = make_sessions()

    first_response = client.post(
        "/auth/logout",
        headers=logout_headers(first.token),
    )

    assert_logout_success(first_response)

    revoked_at = get_revoked_at(first.session_id)

    assert revoked_at is not None

    second_response = client.post(
        "/auth/logout",
        headers=logout_headers(first.token),
    )

    assert_logout_success(second_response)

    assert get_revoked_at(first.session_id) == revoked_at
    assert get_revoked_at(second.session_id) is None


@pytest.mark.parametrize(
    "case",
    [
        "missing-origin",
        "invalid-origin",
        "null-origin",
        "missing-csrf-header",
        "invalid-csrf-header",
    ],
)
def test_logout_rejects_invalid_csrf(
    client: TestClient,
    case: str,
) -> None:
    first, second = make_sessions()

    headers = logout_headers(first.token)

    if case == "missing-origin":
        headers.pop("Origin")

    elif case == "invalid-origin":
        headers["Origin"] = "https://example.com"

    elif case == "null-origin":
        headers["Origin"] = "null"

    elif case == "missing-csrf-header":
        headers.pop(CSRF_HEADER_NAME)

    elif case == "invalid-csrf-header":
        headers[CSRF_HEADER_NAME] = "invalid"

    response = client.post(
        "/auth/logout",
        headers=headers,
    )

    assert response.status_code == 403
    assert response.headers["cache-control"] == "no-store"

    assert "set-cookie" not in response.headers

    assert get_revoked_at(first.session_id) is None
    assert get_revoked_at(second.session_id) is None


def test_logout_rolls_back_on_failure(
    client: TestClient,
    monkeypatch,
) -> None:
    first, second = make_sessions()

    def failing_revoke(db, token):
        assert revoke_session(db, token) is True

        raise HTTPException(
            status_code=503,
            detail="Service unavailable.",
        )

    monkeypatch.setattr(
        auth_router,
        "revoke_session",
        failing_revoke,
    )

    response = client.post(
        "/auth/logout",
        headers=logout_headers(first.token),
    )

    assert response.status_code == 503
    assert "set-cookie" not in response.headers

    assert get_revoked_at(first.session_id) is None
    assert get_revoked_at(second.session_id) is None
