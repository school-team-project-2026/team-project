from datetime import UTC, datetime, timedelta
from uuid import UUID

import pytest
from conftest import TestingSessionLocal
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.core.auth_http import (
    CSRF_HEADER_NAME,
    CSRF_HEADER_VALUE,
    SESSION_COOKIE_NAME,
)
from app.core.config import settings
from app.core.tokens import generate_token
from app.models import InterestItem, User, UserSession
from app.services import session_service
from app.services.session_service import (
    SESSION_IDLE_TIMEOUT,
    IssuedSession,
    create_session,
)

NOW = datetime(2026, 12, 9, 0, 0, tzinfo=UTC)

PAYLOAD = {
    "name": "ブルーアーカイブ",
    "category": "game",
    "comment": "世界観が好き",
}


@pytest.fixture(autouse=True)
def fixed_clock(monkeypatch):
    monkeypatch.setattr(
        session_service,
        "_utc_now",
        lambda: NOW,
    )


def make_session(
    display_name: str = "Hobbix User",
) -> tuple[UUID, IssuedSession]:
    with TestingSessionLocal.begin() as db:
        user = User(display_name=display_name)
        db.add(user)
        db.flush()

        issued = create_session(db, user.id)

        return user.id, issued


def make_headers(
    token: str | None = None,
) -> dict[str, str]:
    headers = {
        "Origin": settings.frontend_origin,
        CSRF_HEADER_NAME: CSRF_HEADER_VALUE,
    }

    if token is not None:
        headers["Cookie"] = f"{SESSION_COOKIE_NAME}={token}"

    return headers


def count_interest_items() -> int:
    with TestingSessionLocal() as db:
        return db.scalar(select(func.count()).select_from(InterestItem)) or 0


def assert_private_response(response) -> None:
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["referrer-policy"] == "no-referrer"


def test_interest_items_are_isolated_by_owner(
    client: TestClient,
) -> None:
    first_user_id, first_session = make_session("User A")
    second_user_id, second_session = make_session("User B")

    first_headers = make_headers(first_session.token)
    second_headers = make_headers(second_session.token)

    empty_response = client.get(
        "/interest-items",
        headers=first_headers,
    )

    assert empty_response.status_code == 200
    assert empty_response.json() == []

    # User AがUser BのIDを指定して登録を試みる
    first_response = client.post(
        "/interest-items",
        json={
            **PAYLOAD,
            "user_id": str(second_user_id),
        },
        headers=first_headers,
    )

    assert first_response.status_code == 201

    first_item_id = first_response.json()["id"]

    second_response = client.post(
        "/interest-items",
        json={
            **PAYLOAD,
            "name": "映画鑑賞",
        },
        headers=second_headers,
    )

    assert second_response.status_code == 201

    second_item_id = second_response.json()["id"]

    # User AがUser BのIDを指定して一覧取得を試みる
    first_list = client.get(
        "/interest-items",
        params={"user_id": str(second_user_id)},
        headers=first_headers,
    )

    second_list = client.get(
        "/interest-items",
        headers=second_headers,
    )

    assert first_list.status_code == 200
    assert second_list.status_code == 200

    assert [item["id"] for item in first_list.json()] == [first_item_id]

    assert [item["id"] for item in second_list.json()] == [second_item_id]

    assert_private_response(first_list)
    assert_private_response(second_list)

    # DB上の所有者も確認
    with TestingSessionLocal() as db:
        first_item = db.get(InterestItem, first_item_id)
        second_item = db.get(InterestItem, second_item_id)

        assert first_item is not None
        assert second_item is not None

        assert first_item.user_id == first_user_id
        assert second_item.user_id == second_user_id


@pytest.mark.parametrize("method", ["GET", "POST"])
@pytest.mark.parametrize(
    "token_state",
    ["missing", "invalid", "unknown", "duplicate"],
)
def test_interest_items_reject_invalid_authentication(
    client: TestClient,
    method: str,
    token_state: str,
) -> None:
    headers = make_headers()

    if token_state == "invalid":
        headers = make_headers("invalid-token")

    elif token_state == "unknown":
        headers = make_headers(generate_token())

    elif token_state == "duplicate":
        _, issued = make_session()

        headers = make_headers(issued.token)
        headers["Cookie"] += f"; {SESSION_COOKIE_NAME}={issued.token}"

    response = client.request(
        method,
        "/interest-items",
        headers=headers,
        json=PAYLOAD if method == "POST" else None,
    )

    assert response.status_code == 401
    assert response.json() == {"detail": "Authentication required."}

    assert_private_response(response)
    assert count_interest_items() == 0


@pytest.mark.parametrize("method", ["GET", "POST"])
@pytest.mark.parametrize(
    "state",
    ["expired", "idle", "revoked", "inactive"],
)
def test_interest_items_reject_unavailable_session(
    client: TestClient,
    method: str,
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

    response = client.request(
        method,
        "/interest-items",
        headers=make_headers(issued.token),
        json=PAYLOAD if method == "POST" else None,
    )

    assert response.status_code == 401

    assert_private_response(response)
    assert count_interest_items() == 0


@pytest.mark.parametrize(
    "case",
    [
        "missing_origin",
        "invalid_origin",
        "missing_header",
        "invalid_header",
    ],
)
def test_interest_items_reject_invalid_csrf(
    client: TestClient,
    case: str,
) -> None:
    _, issued = make_session()

    headers = make_headers(issued.token)

    if case == "missing_origin":
        headers.pop("Origin")

    elif case == "invalid_origin":
        headers["Origin"] = "https://invalid.example"

    elif case == "missing_header":
        headers.pop(CSRF_HEADER_NAME)

    elif case == "invalid_header":
        headers[CSRF_HEADER_NAME] = "invalid"

    response = client.post(
        "/interest-items",
        json=PAYLOAD,
        headers=headers,
    )

    assert response.status_code == 403

    assert_private_response(response)
    assert count_interest_items() == 0


def test_invalid_interest_item_preserves_transaction(
    client: TestClient,
    monkeypatch,
) -> None:
    _, issued = make_session()

    request_time = NOW + timedelta(minutes=10)

    monkeypatch.setattr(
        session_service,
        "_utc_now",
        lambda: request_time,
    )

    response = client.post(
        "/interest-items",
        json={
            **PAYLOAD,
            "name": "",
        },
        headers=make_headers(issued.token),
    )

    assert response.status_code == 422

    errors = response.json()["detail"]

    assert isinstance(errors, list)

    assert any(error["loc"] == ["body", "name"] for error in errors)

    assert_private_response(response)
    assert count_interest_items() == 0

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
            == NOW
        )
