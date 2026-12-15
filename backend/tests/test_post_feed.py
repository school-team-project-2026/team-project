import base64
import json
from datetime import UTC, datetime, timedelta
from uuid import UUID

import pytest
from conftest import TestingSessionLocal
from fastapi.testclient import TestClient
from test_post_creation import NOW, make_session
from test_post_read import (
    PUBLIC_FIELDS,
    create_test_post,
    read_headers,
)

from app.models.post import Post
from app.services import session_service


@pytest.fixture(autouse=True)
def fixed_clock(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        session_service,
        "_utc_now",
        lambda: NOW,
    )


def test_feed_returns_empty_page(
    client: TestClient,
) -> None:
    _, token = make_session()

    response = client.get(
        "/posts/feed",
        headers=read_headers(token),
    )

    assert response.status_code == 200
    assert response.json() == {
        "items": [],
        "next_cursor": None,
    }

    assert response.headers["Cache-Control"] == "no-store"
    assert response.headers["Referrer-Policy"] == "no-referrer"


def test_feed_returns_all_users_posts(
    client: TestClient,
) -> None:
    _, token_a = make_session()
    _, token_b = make_session()

    post_a = create_test_post(
        client,
        token_a,
        content="ユーザーAの投稿",
    )

    post_b = create_test_post(
        client,
        token_b,
        content="ユーザーBの投稿",
    )

    response = client.get(
        "/posts/feed",
        headers=read_headers(token_a),
    )

    assert response.status_code == 200

    data = response.json()
    posts = {post["id"]: post for post in data["items"]}

    assert len(posts) == 2

    assert posts[post_a["id"]]["is_mine"] is True
    assert posts[post_b["id"]]["is_mine"] is False

    for post in posts.values():
        assert set(post) == PUBLIC_FIELDS

    assert data["next_cursor"] is None


def test_feed_filters_by_hobby_label(
    client: TestClient,
) -> None:
    _, token = make_session()

    expected = create_test_post(
        client,
        token,
        hobby_label="音楽",
    )

    create_test_post(
        client,
        token,
        hobby_label="音楽鑑賞",
    )

    create_test_post(
        client,
        token,
        hobby_label="ゲーム",
    )

    response = client.get(
        "/posts/feed",
        params={"hobby_label": " 音楽 "},
        headers=read_headers(token),
    )

    assert response.status_code == 200

    data = response.json()

    assert data["items"] == [expected]
    assert data["next_cursor"] is None


def test_feed_cursor_pagination(
    client: TestClient,
) -> None:
    user_id, token = make_session()

    created_at = datetime(
        2026,
        12,
        10,
        tzinfo=UTC,
    )

    with TestingSessionLocal.begin() as db:
        db.add_all(
            [
                Post(
                    id=UUID(int=1),
                    author_user_id=user_id,
                    hobby_label="音楽",
                    content="古い投稿",
                    created_at=created_at - timedelta(days=1),
                ),
                Post(
                    id=UUID(int=2),
                    author_user_id=user_id,
                    hobby_label="音楽",
                    content="新しい投稿A",
                    created_at=created_at,
                ),
                Post(
                    id=UUID(int=3),
                    author_user_id=user_id,
                    hobby_label="音楽",
                    content="新しい投稿B",
                    created_at=created_at,
                ),
            ],
        )

    first_response = client.get(
        "/posts/feed",
        params={"limit": 2},
        headers=read_headers(token),
    )

    assert first_response.status_code == 200

    first_page = first_response.json()

    assert [post["id"] for post in first_page["items"]] == [
        str(UUID(int=3)),
        str(UUID(int=2)),
    ]

    cursor = first_page["next_cursor"]

    assert isinstance(cursor, str)
    assert cursor

    second_response = client.get(
        "/posts/feed",
        params={
            "limit": 2,
            "cursor": cursor,
        },
        headers=read_headers(token),
    )

    assert second_response.status_code == 200

    second_page = second_response.json()

    assert [post["id"] for post in second_page["items"]] == [
        str(UUID(int=1)),
    ]

    assert second_page["next_cursor"] is None


def test_feed_requires_authentication(
    client: TestClient,
) -> None:
    response = client.get("/posts/feed")

    assert response.status_code == 401
    assert response.headers["Cache-Control"] == "no-store"


@pytest.mark.parametrize(
    "params",
    [
        {"limit": 0},
        {"limit": 101},
        {"limit": "invalid"},
        {"hobby_label": " "},
        {"hobby_label": "a" * 51},
        {"hobby_label": "\x00"},
    ],
)
def test_feed_rejects_invalid_query(
    client: TestClient,
    params: dict[str, int | str],
) -> None:
    _, token = make_session()

    response = client.get(
        "/posts/feed",
        params=params,
        headers=read_headers(token),
    )

    assert response.status_code == 422
    assert response.headers["Cache-Control"] == "no-store"


@pytest.mark.parametrize(
    "cursor",
    [
        "",
        "invalid!",
        "A",
        "YQ",
        "e30",
        "a" * 1025,
    ],
)
def test_feed_rejects_invalid_cursor(
    client: TestClient,
    cursor: str,
) -> None:
    _, token = make_session()

    response = client.get(
        "/posts/feed",
        params={"cursor": cursor},
        headers=read_headers(token),
    )

    assert response.status_code == 422
    assert response.headers["Cache-Control"] == "no-store"


@pytest.mark.parametrize(
    "overrides",
    [
        {"version": 2},
        {"created_at": "invalid"},
        {"created_at": "2026-12-10T00:00:00"},
        {"post_id": "invalid-uuid"},
        {"hobby_label": "\x00"},
        {"unexpected": "field"},
        {"version": True},
        {"version": 1.0},
        {"created_at": "1796860800"},
    ],
)
def test_feed_rejects_invalid_cursor_payload(
    client: TestClient,
    overrides: dict,
) -> None:
    _, token = make_session()

    payload = {
        "version": 1,
        "created_at": "2026-12-10T00:00:00Z",
        "post_id": str(UUID(int=1)),
        "hobby_label": None,
    }
    payload.update(overrides)

    cursor = (
        base64.urlsafe_b64encode(
            json.dumps(payload).encode("utf-8"),
        )
        .decode("ascii")
        .rstrip("=")
    )

    response = client.get(
        "/posts/feed",
        params={"cursor": cursor},
        headers=read_headers(token),
    )

    assert response.status_code == 422
    assert response.headers["Cache-Control"] == "no-store"


@pytest.mark.parametrize(
    "next_filter",
    [
        None,
        "ゲーム",
    ],
)
def test_feed_rejects_cursor_filter_mismatch(
    client: TestClient,
    next_filter: str | None,
) -> None:
    _, token = make_session()

    create_test_post(
        client,
        token,
        hobby_label="音楽",
    )

    create_test_post(
        client,
        token,
        hobby_label="音楽",
    )

    first_response = client.get(
        "/posts/feed",
        params={
            "limit": 1,
            "hobby_label": "音楽",
        },
        headers=read_headers(token),
    )

    assert first_response.status_code == 200

    cursor = first_response.json()["next_cursor"]
    assert cursor is not None

    params = {
        "cursor": cursor,
        "limit": 1,
    }

    if next_filter is not None:
        params["hobby_label"] = next_filter

    response = client.get(
        "/posts/feed",
        params=params,
        headers=read_headers(token),
    )

    assert response.status_code == 422
    assert response.headers["Cache-Control"] == "no-store"


def test_feed_pagination_survives_post_changes(
    client: TestClient,
) -> None:
    user_id, token = make_session()

    created_at = datetime(
        2026,
        12,
        10,
        tzinfo=UTC,
    )

    with TestingSessionLocal.begin() as db:
        db.add_all(
            [
                Post(
                    id=UUID(int=1),
                    author_user_id=user_id,
                    hobby_label="音楽",
                    content="古い投稿",
                    created_at=created_at - timedelta(days=1),
                ),
                Post(
                    id=UUID(int=2),
                    author_user_id=user_id,
                    hobby_label="音楽",
                    content="投稿A",
                    created_at=created_at,
                ),
                Post(
                    id=UUID(int=3),
                    author_user_id=user_id,
                    hobby_label="音楽",
                    content="投稿B",
                    created_at=created_at,
                ),
            ],
        )

    first_response = client.get(
        "/posts/feed",
        params={"limit": 2},
        headers=read_headers(token),
    )

    assert first_response.status_code == 200

    first_page = first_response.json()

    assert [post["id"] for post in first_page["items"]] == [
        str(UUID(int=3)),
        str(UUID(int=2)),
    ]

    cursor = first_page["next_cursor"]
    assert cursor is not None

    with TestingSessionLocal.begin() as db:
        deleted_post = db.get(Post, UUID(int=2))
        assert deleted_post is not None

        db.delete(deleted_post)

        db.add(
            Post(
                id=UUID(int=4),
                author_user_id=user_id,
                hobby_label="音楽",
                content="新規投稿",
                created_at=created_at + timedelta(days=1),
            ),
        )

    second_response = client.get(
        "/posts/feed",
        params={
            "limit": 2,
            "cursor": cursor,
        },
        headers=read_headers(token),
    )

    assert second_response.status_code == 200

    second_page = second_response.json()

    assert [post["id"] for post in second_page["items"]] == [
        str(UUID(int=1)),
    ]

    assert second_page["next_cursor"] is None


def test_feed_paginates_posts_created_through_api(
    client: TestClient,
) -> None:
    _, token = make_session()

    created_posts = [
        create_test_post(
            client,
            token,
            content=f"投稿{i}",
        )
        for i in range(3)
    ]

    expected_ids = {post["id"] for post in created_posts}

    seen_ids: list[str] = []
    cursor = None

    for page_index in range(3):
        params: dict[str, int | str] = {
            "limit": 1,
        }

        if cursor is not None:
            params["cursor"] = cursor

        response = client.get(
            "/posts/feed",
            params=params,
            headers=read_headers(token),
        )

        assert response.status_code == 200

        page = response.json()

        assert len(page["items"]) == 1

        post_id = page["items"][0]["id"]

        assert post_id not in seen_ids

        seen_ids.append(post_id)

        next_cursor = page["next_cursor"]

        if page_index < 2:
            assert next_cursor is not None
            assert next_cursor != cursor
        else:
            assert next_cursor is None

        cursor = next_cursor

    assert set(seen_ids) == expected_ids


def test_feed_preserves_microsecond_order(
    client: TestClient,
) -> None:
    user_id, token = make_session()

    created_at = datetime(
        2026,
        12,
        10,
        tzinfo=UTC,
    )

    with TestingSessionLocal.begin() as db:
        db.add_all(
            [
                Post(
                    id=UUID(int=3),
                    author_user_id=user_id,
                    hobby_label="音楽",
                    content="古い投稿",
                    created_at=created_at,
                ),
                Post(
                    id=UUID(int=2),
                    author_user_id=user_id,
                    hobby_label="音楽",
                    content="新しい投稿",
                    created_at=created_at
                    + timedelta(
                        microseconds=1,
                    ),
                ),
                Post(
                    id=UUID(int=1),
                    author_user_id=user_id,
                    hobby_label="音楽",
                    content="最新の投稿",
                    created_at=created_at
                    + timedelta(
                        microseconds=2,
                    ),
                ),
            ],
        )

    cursor = None
    actual_ids: list[str] = []

    for page_index in range(3):
        params: dict[str, int | str] = {
            "limit": 1,
        }

        if cursor is not None:
            params["cursor"] = cursor

        response = client.get(
            "/posts/feed",
            params=params,
            headers=read_headers(token),
        )

        assert response.status_code == 200

        page = response.json()

        assert len(page["items"]) == 1

        actual_ids.append(page["items"][0]["id"])

        cursor = page["next_cursor"]

        if page_index < 2:
            assert cursor is not None

    assert actual_ids == [
        str(UUID(int=1)),
        str(UUID(int=2)),
        str(UUID(int=3)),
    ]

    assert cursor is None
