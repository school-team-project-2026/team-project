from uuid import uuid4

import pytest
from conftest import TestingSessionLocal
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from test_post_creation import NOW, make_headers, make_session
from test_post_read import create_test_post, read_headers

from app.models.post_like import PostLike
from app.services import session_service


@pytest.fixture(autouse=True)
def fixed_clock(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        session_service,
        "_utc_now",
        lambda: NOW,
    )


def count_likes() -> int:
    with TestingSessionLocal() as db:
        return (
            db.scalar(
                select(func.count()).select_from(PostLike),
            )
            or 0
        )


def test_like_is_idempotent(
    client: TestClient,
) -> None:
    _, author_token = make_session()
    _, reader_token = make_session()

    post = create_test_post(client, author_token)

    url = f"/posts/{post['id']}/like"

    first = client.put(
        url,
        headers=make_headers(reader_token),
    )

    assert first.status_code == 200
    assert first.json() == {
        "post_id": post["id"],
        "like_count": 1,
        "is_liked": True,
    }

    second = client.put(
        url,
        headers=make_headers(reader_token),
    )

    assert second.status_code == 200
    assert second.json() == first.json()

    assert second.headers["Cache-Control"] == "no-store"
    assert second.headers["Referrer-Policy"] == "no-referrer"

    assert count_likes() == 1


def test_unlike_only_removes_current_users_like(
    client: TestClient,
) -> None:
    _, author_token = make_session()
    _, reader_token = make_session()

    post = create_test_post(client, author_token)

    url = f"/posts/{post['id']}/like"

    first = client.put(
        url,
        headers=make_headers(author_token),
    )

    assert first.status_code == 200
    assert first.json()["like_count"] == 1

    second = client.put(
        url,
        headers=make_headers(reader_token),
    )

    assert second.status_code == 200
    assert second.json()["like_count"] == 2

    for _ in range(2):
        response = client.delete(
            url,
            headers=make_headers(reader_token),
        )

        assert response.status_code == 200
        assert response.json() == {
            "post_id": post["id"],
            "like_count": 1,
            "is_liked": False,
        }

    assert count_likes() == 1

    remaining = client.put(
        url,
        headers=make_headers(author_token),
    )

    assert remaining.status_code == 200
    assert remaining.json()["is_liked"] is True
    assert remaining.json()["like_count"] == 1

    last = client.delete(
        url,
        headers=make_headers(author_token),
    )

    assert last.status_code == 200
    assert last.json()["like_count"] == 0
    assert last.json()["is_liked"] is False

    assert count_likes() == 0


@pytest.mark.parametrize("method", ["PUT", "DELETE"])
def test_like_rejects_missing_post(
    client: TestClient,
    method: str,
) -> None:
    _, token = make_session()

    response = client.request(
        method,
        f"/posts/{uuid4()}/like",
        headers=make_headers(token),
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Post not found."
    assert response.headers["Cache-Control"] == "no-store"

    assert count_likes() == 0


@pytest.mark.parametrize("method", ["PUT", "DELETE"])
def test_like_requires_authentication(
    client: TestClient,
    method: str,
) -> None:
    _, token = make_session()

    post = create_test_post(client, token)

    headers = {
        key: value
        for key, value in make_headers(token).items()
        if key.lower() != "cookie"
    }

    response = client.request(
        method,
        f"/posts/{post['id']}/like",
        headers=headers,
    )

    assert response.status_code == 401
    assert response.headers["Cache-Control"] == "no-store"

    assert count_likes() == 0


@pytest.mark.parametrize("method", ["PUT", "DELETE"])
def test_like_requires_csrf(
    client: TestClient,
    method: str,
) -> None:
    _, token = make_session()

    post = create_test_post(client, token)

    response = client.request(
        method,
        f"/posts/{post['id']}/like",
        headers=read_headers(token),
    )

    assert response.status_code == 403
    assert response.headers["Cache-Control"] == "no-store"

    assert count_likes() == 0


@pytest.mark.parametrize("method", ["PUT", "DELETE"])
def test_like_rejects_invalid_post_id(
    client: TestClient,
    method: str,
) -> None:
    _, token = make_session()

    response = client.request(
        method,
        "/posts/invalid-uuid/like",
        headers=make_headers(token),
    )

    assert response.status_code == 422
    assert response.headers["Cache-Control"] == "no-store"

    assert count_likes() == 0
