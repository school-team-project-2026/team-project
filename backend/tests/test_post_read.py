from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from conftest import TestingSessionLocal
from fastapi.testclient import TestClient
from test_post_creation import (
    NOW,
    make_headers,
    make_session,
)

from app.core.auth_http import SESSION_COOKIE_NAME
from app.models.post import Post
from app.services import session_service

PUBLIC_FIELDS = {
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


@pytest.fixture(autouse=True)
def fixed_clock(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        session_service,
        "_utc_now",
        lambda: NOW,
    )


def read_headers(token: str) -> dict[str, str]:
    return {
        "Cookie": f"{SESSION_COOKIE_NAME}={token}",
    }


def create_test_post(
    client: TestClient,
    token: str,
    hobby_label: str = "音楽",
    content: str = "趣味の投稿です。",
) -> dict:
    response = client.post(
        "/posts",
        json={
            "hobby_label": hobby_label,
            "content": content,
        },
        headers=make_headers(token),
    )

    assert response.status_code == 201

    return response.json()


def test_list_posts_returns_empty_list(
    client: TestClient,
) -> None:
    _, token = make_session()

    response = client.get(
        "/posts",
        headers=read_headers(token),
    )

    assert response.status_code == 200
    assert response.json() == []

    assert response.headers["Cache-Control"] == "no-store"
    assert response.headers["Referrer-Policy"] == "no-referrer"


def test_list_posts_returns_all_users_posts(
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
        "/posts",
        headers=read_headers(token_a),
    )

    assert response.status_code == 200

    posts = {post["id"]: post for post in response.json()}

    assert len(posts) == 2

    assert posts[post_a["id"]]["is_mine"] is True
    assert posts[post_b["id"]]["is_mine"] is False

    for post in posts.values():
        assert set(post) == PUBLIC_FIELDS


def test_list_posts_calculates_is_mine_per_user(
    client: TestClient,
) -> None:
    _, token_a = make_session()
    _, token_b = make_session()

    post = create_test_post(client, token_a)

    response_a = client.get(
        "/posts",
        headers=read_headers(token_a),
    )

    response_b = client.get(
        "/posts",
        headers=read_headers(token_b),
    )

    assert response_a.status_code == 200
    assert response_b.status_code == 200

    result_a = response_a.json()[0]
    result_b = response_b.json()[0]

    assert result_a["id"] == post["id"]
    assert result_b["id"] == post["id"]

    assert result_a["is_mine"] is True
    assert result_b["is_mine"] is False

    assert {key: value for key, value in result_a.items() if key != "is_mine"} == {
        key: value for key, value in result_b.items() if key != "is_mine"
    }


@pytest.mark.parametrize("is_owner", [True, False])
def test_get_post(
    client: TestClient,
    is_owner: bool,
) -> None:
    _, owner_token = make_session()
    _, other_token = make_session()

    post = create_test_post(client, owner_token)

    token = owner_token if is_owner else other_token

    response = client.get(
        f"/posts/{post['id']}",
        headers=read_headers(token),
    )

    assert response.status_code == 200

    data = response.json()

    assert set(data) == PUBLIC_FIELDS
    assert data["id"] == post["id"]
    assert data["content"] == post["content"]
    assert data["is_mine"] is is_owner

    assert response.headers["Cache-Control"] == "no-store"
    assert response.headers["Referrer-Policy"] == "no-referrer"


def test_get_post_returns_404_for_missing_post(
    client: TestClient,
) -> None:
    _, token = make_session()

    response = client.get(
        f"/posts/{uuid4()}",
        headers=read_headers(token),
    )

    assert response.status_code == 404
    assert response.headers["Cache-Control"] == "no-store"


def test_get_post_rejects_invalid_uuid(
    client: TestClient,
) -> None:
    _, token = make_session()

    response = client.get(
        "/posts/not-a-uuid",
        headers=read_headers(token),
    )

    assert response.status_code == 422


@pytest.mark.parametrize("detail", [False, True])
def test_read_posts_requires_authentication(
    client: TestClient,
    detail: bool,
) -> None:
    _, token = make_session()
    post = create_test_post(client, token)

    path = f"/posts/{post['id']}" if detail else "/posts"

    response = client.get(path)

    assert response.status_code == 401
    assert response.headers["Cache-Control"] == "no-store"


@pytest.mark.parametrize(
    "params",
    [
        {"limit": 0},
        {"limit": -1},
        {"limit": 101},
        {"limit": "invalid"},
        {"offset": -1},
        {"offset": 2_147_483_648},
        {"offset": "invalid"},
    ],
)
def test_list_posts_rejects_invalid_pagination(
    client: TestClient,
    params: dict[str, int | str],
) -> None:
    _, token = make_session()

    response = client.get(
        "/posts",
        params=params,
        headers=read_headers(token),
    )

    assert response.status_code == 422


def test_list_posts_orders_and_paginates(
    client: TestClient,
) -> None:
    user_id, token = make_session()

    created_at = datetime(
        2026,
        12,
        10,
        0,
        0,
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
                    hobby_label="読書",
                    content="新しい投稿A",
                    created_at=created_at,
                ),
                Post(
                    id=UUID(int=3),
                    author_user_id=user_id,
                    hobby_label="ゲーム",
                    content="新しい投稿B",
                    created_at=created_at,
                ),
            ],
        )

    response_all = client.get(
        "/posts",
        headers=read_headers(token),
    )

    assert response_all.status_code == 200

    assert [post["id"] for post in response_all.json()] == [
        str(UUID(int=3)),
        str(UUID(int=2)),
        str(UUID(int=1)),
    ]

    response_first = client.get(
        "/posts",
        params={"limit": 2, "offset": 0},
        headers=read_headers(token),
    )

    assert response_first.status_code == 200

    assert [post["id"] for post in response_first.json()] == [
        str(UUID(int=3)),
        str(UUID(int=2)),
    ]

    response_second = client.get(
        "/posts",
        params={"limit": 2, "offset": 2},
        headers=read_headers(token),
    )

    assert response_second.status_code == 200

    assert [post["id"] for post in response_second.json()] == [
        str(UUID(int=1)),
    ]


@pytest.mark.parametrize(
    ("params", "expected_count"),
    [
        ({}, 20),
        ({"limit": 1}, 1),
        ({"limit": 100}, 100),
        ({"limit": 100, "offset": 100}, 1),
        ({"offset": 101}, 0),
        ({"offset": 2_147_483_647}, 0),
    ],
)
def test_list_posts_accepts_pagination_boundaries(
    client: TestClient,
    params: dict[str, int],
    expected_count: int,
) -> None:
    user_id, token = make_session()

    with TestingSessionLocal.begin() as db:
        db.add_all(
            [
                Post(
                    author_user_id=user_id,
                    hobby_label="音楽",
                    content=f"投稿 {index}",
                )
                for index in range(101)
            ],
        )

    response = client.get(
        "/posts",
        params=params,
        headers=read_headers(token),
    )

    assert response.status_code == 200
    assert len(response.json()) == expected_count
