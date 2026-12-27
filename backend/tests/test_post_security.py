from datetime import timedelta
from uuid import UUID

import pytest
from conftest import TestingSessionLocal
from fastapi.testclient import TestClient
from sqlalchemy import select
from test_post_creation import NOW, make_headers, make_session
from test_post_read import create_test_post

from app.core.auth_http import SESSION_COOKIE_NAME
from app.core.tokens import generate_token
from app.models.post import Post
from app.models.user import User
from app.models.user_session import UserSession
from app.services import session_service


@pytest.fixture(autouse=True)
def fixed_clock(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        session_service,
        "_utc_now",
        lambda: NOW,
    )


OPERATIONS = [
    "create",
    "list",
    "detail",
    "update",
    "delete",
]


def snapshot_posts() -> list[tuple]:
    with TestingSessionLocal() as db:
        posts = db.scalars(
            select(Post).order_by(Post.id),
        ).all()

        return [
            (
                post.id,
                post.author_user_id,
                post.hobby_label,
                post.content,
                post.created_at,
                post.updated_at,
            )
            for post in posts
        ]


def call_post_api(
    client: TestClient,
    operation: str,
    post_id: str,
    headers: dict[str, str],
):
    if operation == "create":
        return client.post(
            "/posts",
            json={
                "hobby_label": "読書",
                "content": "新規投稿",
            },
            headers=headers,
        )

    if operation == "list":
        return client.get(
            "/posts",
            headers=headers,
        )

    if operation == "detail":
        return client.get(
            f"/posts/{post_id}",
            headers=headers,
        )

    if operation == "update":
        return client.patch(
            f"/posts/{post_id}",
            json={"content": "更新された投稿"},
            headers=headers,
        )

    if operation == "delete":
        return client.delete(
            f"/posts/{post_id}",
            headers=headers,
        )

    raise ValueError(f"Unknown operation: {operation}")


def invalidate_session(
    user_id: UUID,
    condition: str,
) -> None:
    with TestingSessionLocal.begin() as db:
        user = db.get(User, user_id)

        assert user is not None

        user_session = db.scalars(
            select(UserSession).where(
                UserSession.user_id == user_id,
            ),
        ).one()

        if condition == "revoked":
            user_session.revoked_at = NOW

        elif condition == "absolute_expired":
            # アイドル期限には達していない。
            user_session.last_seen_at = NOW
            user_session.expires_at = NOW

        elif condition == "idle_expired":
            # 絶対期限には達していない。
            user_session.expires_at = NOW + timedelta(days=1)
            user_session.last_seen_at = NOW - timedelta(days=2)

        elif condition == "inactive_user":
            user.is_active = False

        else:
            raise ValueError(
                f"Unknown condition: {condition}",
            )


@pytest.mark.parametrize("operation", OPERATIONS)
@pytest.mark.parametrize(
    "condition",
    [
        "revoked",
        "absolute_expired",
        "idle_expired",
        "inactive_user",
    ],
)
def test_post_api_rejects_invalid_session(
    client: TestClient,
    operation: str,
    condition: str,
) -> None:
    user_id, token = make_session()

    post = create_test_post(client, token)

    invalidate_session(
        user_id,
        condition,
    )

    before = snapshot_posts()

    response = call_post_api(
        client,
        operation,
        post["id"],
        make_headers(token),
    )

    assert response.status_code == 401

    assert response.headers["Cache-Control"] == "no-store"
    assert response.headers["Referrer-Policy"] == "no-referrer"

    assert snapshot_posts() == before


@pytest.mark.parametrize("operation", OPERATIONS)
def test_post_api_rejects_unknown_token(
    client: TestClient,
    operation: str,
) -> None:
    _, token = make_session()

    post = create_test_post(client, token)
    before = snapshot_posts()

    unknown_token = generate_token()

    response = call_post_api(
        client,
        operation,
        post["id"],
        make_headers(unknown_token),
    )

    assert response.status_code == 401
    assert response.headers["Cache-Control"] == "no-store"

    assert snapshot_posts() == before


@pytest.mark.parametrize("operation", OPERATIONS)
def test_post_api_rejects_duplicate_session_cookies(
    client: TestClient,
    operation: str,
) -> None:
    _, token_a = make_session()
    _, token_b = make_session()

    post = create_test_post(client, token_a)
    before = snapshot_posts()

    headers = make_headers()

    headers["Cookie"] = (
        f"{SESSION_COOKIE_NAME}={token_a}; {SESSION_COOKIE_NAME}={token_b}"
    )

    response = call_post_api(
        client,
        operation,
        post["id"],
        headers,
    )

    assert response.status_code == 401
    assert response.headers["Cache-Control"] == "no-store"

    assert snapshot_posts() == before
