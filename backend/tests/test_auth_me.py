from datetime import UTC, datetime, timedelta
from uuid import UUID

import pytest
from conftest import TestingSessionLocal
from fastapi import Request
from fastapi.testclient import TestClient

from app.auth.dependencies import require_current_user_id
from app.core.auth_http import SESSION_COOKIE_NAME
from app.core.tokens import generate_token
from app.models import User, UserSession
from app.services import session_service
from app.services.session_service import (
    SESSION_IDLE_TIMEOUT,
    IssuedSession,
    create_session,
)

NOW = datetime(2026, 12, 7, 3, 0, tzinfo=UTC)


def make_session(
    display_name: str = "Hobbix User",
) -> tuple[UUID, IssuedSession]:
    with TestingSessionLocal.begin() as db:
        user = User(display_name=display_name)
        db.add(user)
        db.flush()

        issued = create_session(db, user.id)

        return user.id, issued


def get_me(
    client: TestClient,
    token: str | None = None,
):
    headers = {}

    if token is not None:
        headers["Cookie"] = f"{SESSION_COOKIE_NAME}={token}"

    return client.get(
        "/auth/me",
        headers=headers,
    )


@pytest.fixture(autouse=True)
def fixed_clock(monkeypatch):
    monkeypatch.setattr(
        session_service,
        "_utc_now",
        lambda: NOW,
    )


def test_get_current_user(
    client: TestClient,
    monkeypatch,
) -> None:
    user_id, issued = make_session()

    request_time = NOW + timedelta(minutes=10)

    monkeypatch.setattr(
        session_service,
        "_utc_now",
        lambda: request_time,
    )

    response = get_me(client, issued.token)

    assert response.status_code == 200
    assert response.json() == {
        "id": str(user_id),
        "display_name": "Hobbix User",
    }

    assert response.headers["cache-control"] == "no-store"
    assert response.headers["referrer-policy"] == "no-referrer"
    assert "set-cookie" not in response.headers
    assert issued.token not in response.text

    with TestingSessionLocal() as db:
        stored = db.get(UserSession, issued.session_id)

        assert stored is not None
        assert (
            stored.last_seen_at.replace(
                tzinfo=UTC,
            )
            == request_time
        )

        assert stored.expires_at.replace(
            tzinfo=UTC,
        ) == issued.expires_at.replace(tzinfo=UTC)


def test_get_current_user_isolated(
    client: TestClient,
    monkeypatch,
) -> None:
    first_user_id, first_session = make_session(
        "First User",
    )
    second_user_id, second_session = make_session(
        "Second User",
    )

    request_time = NOW + timedelta(minutes=10)

    monkeypatch.setattr(
        session_service,
        "_utc_now",
        lambda: request_time,
    )

    response = client.get(
        "/auth/me",
        params={"user_id": str(second_user_id)},
        headers={
            "Cookie": (f"{SESSION_COOKIE_NAME}={first_session.token}"),
        },
    )

    assert response.status_code == 200
    assert response.json() == {
        "id": str(first_user_id),
        "display_name": "First User",
    }

    with TestingSessionLocal() as db:
        first = db.get(UserSession, first_session.session_id)
        second = db.get(UserSession, second_session.session_id)

        assert first is not None
        assert second is not None

        assert (
            first.last_seen_at.replace(
                tzinfo=UTC,
            )
            == request_time
        )

        assert (
            second.last_seen_at.replace(
                tzinfo=UTC,
            )
            == NOW
        )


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
def test_get_current_user_rejects_invalid_token(
    client: TestClient,
    token: str | None,
) -> None:
    response = get_me(client, token)

    assert response.status_code == 401
    assert response.json() == {
        "detail": "Authentication required.",
    }

    assert response.headers["cache-control"] == "no-store"
    assert response.headers["referrer-policy"] == "no-referrer"
    assert "set-cookie" not in response.headers


@pytest.mark.parametrize(
    "state",
    [
        "expired",
        "idle",
        "revoked",
        "inactive",
    ],
)
def test_get_current_user_rejects_unavailable_session(
    client: TestClient,
    state: str,
) -> None:
    user_id, issued = make_session()

    with TestingSessionLocal.begin() as db:
        stored = db.get(
            UserSession,
            issued.session_id,
        )
        user = db.get(User, user_id)

        assert stored is not None
        assert user is not None

        if state == "expired":
            stored.expires_at = NOW

        elif state == "idle":
            stored.last_seen_at = NOW - SESSION_IDLE_TIMEOUT

        elif state == "revoked":
            stored.revoked_at = NOW

        elif state == "inactive":
            user.is_active = False

        previous_last_seen = stored.last_seen_at.replace(
            tzinfo=UTC,
        )

    response = get_me(client, issued.token)

    assert response.status_code == 401
    assert response.json() == {
        "detail": "Authentication required.",
    }

    assert response.headers["cache-control"] == "no-store"
    assert "set-cookie" not in response.headers

    with TestingSessionLocal() as db:
        stored = db.get(
            UserSession,
            issued.session_id,
        )

        assert stored is not None

        assert (
            stored.last_seen_at.replace(
                tzinfo=UTC,
            )
            == previous_last_seen
        )


def test_auth_dependency_allows_caller_rollback(
    client: TestClient,
    monkeypatch,
) -> None:
    user_id, issued = make_session()

    request_time = NOW + timedelta(minutes=10)

    monkeypatch.setattr(
        session_service,
        "_utc_now",
        lambda: request_time,
    )

    request = Request(
        {
            "type": "http",
            "headers": [
                (
                    b"cookie",
                    (f"{SESSION_COOKIE_NAME}={issued.token}").encode("ascii"),
                ),
            ],
        }
    )

    with TestingSessionLocal() as db:
        authenticated_user_id = require_current_user_id(
            request,
            db,
        )

        assert authenticated_user_id == user_id
        assert db.in_transaction()

        stored = db.get(UserSession, issued.session_id)

        assert stored is not None
        assert (
            stored.last_seen_at.replace(
                tzinfo=UTC,
            )
            == request_time
        )

        db.rollback()

    with TestingSessionLocal() as db:
        stored = db.get(UserSession, issued.session_id)

        assert stored is not None
        assert (
            stored.last_seen_at.replace(
                tzinfo=UTC,
            )
            == NOW
        )
