from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest
from conftest import TestingSessionLocal
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.core.auth_http import SESSION_COOKIE_NAME
from app.core.config import settings
from app.models.post import Post
from app.models.user import User
from app.services import session_service

NOW = datetime(2026, 12, 10, tzinfo=UTC)

VALID_PAYLOAD = {
    "hobby_label": "音楽",
    "content": "ジャズが好きです。",
}


@pytest.fixture(autouse=True)
def fixed_clock(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        session_service,
        "_utc_now",
        lambda: NOW,
    )


def make_session() -> tuple[UUID, str]:
    with TestingSessionLocal.begin() as db:
        user = User(display_name="Hobbix User")

        db.add(user)
        db.flush()

        issued = session_service.create_session(
            db,
            user.id,
        )

        return user.id, issued.token


def make_headers(
    token: str | None = None,
) -> dict[str, str]:
    headers = {
        "Origin": settings.frontend_origin,
        "X-Hobbix-CSRF": "1",
    }

    if token is not None:
        headers["Cookie"] = f"{SESSION_COOKIE_NAME}={token}"

    return headers


def count_posts() -> int:
    with TestingSessionLocal() as db:
        return (
            db.scalar(
                select(func.count()).select_from(Post),
            )
            or 0
        )


def test_create_post(client: TestClient) -> None:
    user_id, token = make_session()

    response = client.post(
        "/posts",
        json={
            "hobby_label": "  音楽  ",
            "content": "  ジャズが好きです。  ",
        },
        headers=make_headers(token),
    )

    assert response.status_code == 201

    data = response.json()

    assert set(data) == {
        "id",
        "hobby_label",
        "content",
        "created_at",
        "updated_at",
        "is_mine",
        "like_count",
        "is_liked",
        "shared_recommendation",
    }

    assert data["hobby_label"] == "音楽"
    assert data["content"] == "ジャズが好きです。"
    assert data["is_mine"] is True
    assert data["shared_recommendation"] is None

    assert response.headers["Cache-Control"] == "no-store"
    assert response.headers["Referrer-Policy"] == "no-referrer"

    with TestingSessionLocal() as db:
        post = db.get(Post, UUID(data["id"]))

        assert post is not None
        assert post.author_user_id == user_id
        assert post.hobby_label == "音楽"
        assert post.content == "ジャズが好きです。"
        assert post.created_at is not None
        assert post.updated_at is not None

    assert count_posts() == 1


def test_create_post_requires_authentication(
    client: TestClient,
) -> None:
    response = client.post(
        "/posts",
        json=VALID_PAYLOAD,
        headers=make_headers(),
    )

    assert response.status_code == 401
    assert count_posts() == 0


@pytest.mark.parametrize(
    "csrf_case",
    [
        "missing_header",
        "invalid_header",
        "invalid_origin",
    ],
)
def test_create_post_requires_valid_csrf(
    client: TestClient,
    csrf_case: str,
) -> None:
    _, token = make_session()
    headers = make_headers(token)

    if csrf_case == "missing_header":
        headers.pop("X-Hobbix-CSRF")

    elif csrf_case == "invalid_header":
        headers["X-Hobbix-CSRF"] = "invalid"

    elif csrf_case == "invalid_origin":
        headers["Origin"] = "https://example.invalid"

    response = client.post(
        "/posts",
        json=VALID_PAYLOAD,
        headers=headers,
    )

    assert response.status_code == 403
    assert count_posts() == 0


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"hobby_label": "音楽"},
        {"content": "趣味の投稿です。"},
        {"hobby_label": " ", "content": "投稿"},
        {"hobby_label": "音楽", "content": " "},
        {"hobby_label": "あ" * 51, "content": "投稿"},
        {"hobby_label": "音楽", "content": "あ" * 501},
        {"hobby_label": "音楽", "content": "投稿\x00本文"},
    ],
)
def test_create_post_rejects_invalid_payload(
    client: TestClient,
    payload: dict[str, object],
) -> None:
    _, token = make_session()

    response = client.post(
        "/posts",
        json=payload,
        headers=make_headers(token),
    )

    assert response.status_code == 422
    assert count_posts() == 0


def test_create_post_rejects_author_spoofing(
    client: TestClient,
) -> None:
    _, token = make_session()
    other_user_id, _ = make_session()

    response = client.post(
        "/posts",
        json={
            **VALID_PAYLOAD,
            "author_user_id": str(other_user_id),
        },
        headers=make_headers(token),
    )

    assert response.status_code == 422
    assert count_posts() == 0


def test_create_post_rejects_client_generated_id(
    client: TestClient,
) -> None:
    _, token = make_session()

    response = client.post(
        "/posts",
        json={
            **VALID_PAYLOAD,
            "id": str(uuid4()),
        },
        headers=make_headers(token),
    )

    assert response.status_code == 422
    assert count_posts() == 0
