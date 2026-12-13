from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest
from conftest import TestingSessionLocal
from fastapi.testclient import TestClient
from test_post_creation import (
    NOW,
    count_posts,
    make_headers,
    make_session,
)
from test_post_read import create_test_post, read_headers

from app.models.post import Post
from app.services import session_service


@pytest.fixture(autouse=True)
def fixed_clock(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        session_service,
        "_utc_now",
        lambda: NOW,
    )


@pytest.mark.parametrize(
    ("payload", "expected_label", "expected_content"),
    [
        (
            {"hobby_label": "  読書  "},
            "読書",
            "元の投稿",
        ),
        (
            {"content": "  更新した投稿  "},
            "音楽",
            "更新した投稿",
        ),
        (
            {
                "hobby_label": "ゲーム",
                "content": "RPGが好きです。",
            },
            "ゲーム",
            "RPGが好きです。",
        ),
    ],
)
def test_update_post(
    client: TestClient,
    payload: dict[str, str],
    expected_label: str,
    expected_content: str,
) -> None:
    user_id, token = make_session()

    original = create_test_post(
        client,
        token,
        hobby_label="音楽",
        content="元の投稿",
    )

    post_id = UUID(original["id"])

    # 更新日時の変化を確実に検証するため、
    # 更新前の日時を過去に設定する。
    with TestingSessionLocal.begin() as db:
        post = db.get(Post, post_id)

        assert post is not None

        post.updated_at = datetime(
            2026,
            1,
            1,
            tzinfo=UTC,
        )

    response = client.patch(
        f"/posts/{post_id}",
        json=payload,
        headers=make_headers(token),
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == original["id"]
    assert data["hobby_label"] == expected_label
    assert data["content"] == expected_content
    assert data["created_at"] == original["created_at"]
    assert data["is_mine"] is True
    assert "author_user_id" not in data

    updated_at = datetime.fromisoformat(data["updated_at"])

    if updated_at.tzinfo is None:
        updated_at = updated_at.replace(tzinfo=UTC)

    assert updated_at > datetime(
        2026,
        1,
        1,
        tzinfo=UTC,
    )

    assert response.headers["Cache-Control"] == "no-store"

    with TestingSessionLocal() as db:
        post = db.get(Post, post_id)

        assert post is not None
        assert post.author_user_id == user_id
        assert post.hobby_label == expected_label
        assert post.content == expected_content

    assert count_posts() == 1


def test_delete_post(client: TestClient) -> None:
    _, token = make_session()
    post = create_test_post(client, token)

    response = client.delete(
        f"/posts/{post['id']}",
        headers=make_headers(token),
    )

    assert response.status_code == 204
    assert response.content == b""
    assert response.headers["Cache-Control"] == "no-store"

    assert count_posts() == 0

    read_response = client.get(
        f"/posts/{post['id']}",
        headers=read_headers(token),
    )

    assert read_response.status_code == 404


def test_delete_post_does_not_affect_other_posts(
    client: TestClient,
) -> None:
    _, token_a = make_session()
    _, token_b = make_session()

    target = create_test_post(client, token_a)
    remaining_a = create_test_post(client, token_a)
    remaining_b = create_test_post(client, token_b)

    response = client.delete(
        f"/posts/{target['id']}",
        headers=make_headers(token_a),
    )

    assert response.status_code == 204

    with TestingSessionLocal() as db:
        assert db.get(Post, UUID(target["id"])) is None

        assert (
            db.get(
                Post,
                UUID(remaining_a["id"]),
            )
            is not None
        )

        assert (
            db.get(
                Post,
                UUID(remaining_b["id"]),
            )
            is not None
        )

    assert count_posts() == 2


@pytest.mark.parametrize("method", ["PATCH", "DELETE"])
def test_other_user_cannot_mutate_post(
    client: TestClient,
    method: str,
) -> None:
    owner_id, owner_token = make_session()
    _, other_token = make_session()

    post = create_test_post(
        client,
        owner_token,
        content="変更してはいけない投稿",
    )

    path = f"/posts/{post['id']}"

    if method == "PATCH":
        response = client.patch(
            path,
            json={"content": "不正な変更"},
            headers=make_headers(other_token),
        )
    else:
        response = client.delete(
            path,
            headers=make_headers(other_token),
        )

    assert response.status_code == 404

    with TestingSessionLocal() as db:
        stored = db.get(Post, UUID(post["id"]))

        assert stored is not None
        assert stored.author_user_id == owner_id
        assert stored.content == "変更してはいけない投稿"

    assert count_posts() == 1


@pytest.mark.parametrize("method", ["PATCH", "DELETE"])
def test_missing_and_other_post_return_same_response(
    client: TestClient,
    method: str,
) -> None:
    _, owner_token = make_session()
    _, other_token = make_session()

    post = create_test_post(client, owner_token)

    paths = [
        f"/posts/{post['id']}",
        f"/posts/{uuid4()}",
    ]

    responses = []

    for path in paths:
        if method == "PATCH":
            response = client.patch(
                path,
                json={"content": "更新"},
                headers=make_headers(other_token),
            )
        else:
            response = client.delete(
                path,
                headers=make_headers(other_token),
            )

        responses.append(response)

    assert responses[0].status_code == 404
    assert responses[1].status_code == 404
    assert responses[0].json() == responses[1].json()

    assert count_posts() == 1


@pytest.mark.parametrize("method", ["PATCH", "DELETE"])
def test_mutation_requires_authentication(
    client: TestClient,
    method: str,
) -> None:
    _, token = make_session()
    post = create_test_post(client, token)

    path = f"/posts/{post['id']}"

    if method == "PATCH":
        response = client.patch(
            path,
            json={"content": "不正な更新"},
            headers=make_headers(),
        )
    else:
        response = client.delete(
            path,
            headers=make_headers(),
        )

    assert response.status_code == 401
    assert count_posts() == 1

    with TestingSessionLocal() as db:
        stored = db.get(Post, UUID(post["id"]))

        assert stored is not None
        assert stored.content == post["content"]


@pytest.mark.parametrize("method", ["PATCH", "DELETE"])
@pytest.mark.parametrize(
    "csrf_case",
    [
        "missing_header",
        "invalid_header",
        "invalid_origin",
    ],
)
def test_mutation_requires_valid_csrf(
    client: TestClient,
    method: str,
    csrf_case: str,
) -> None:
    _, token = make_session()
    post = create_test_post(client, token)

    headers = make_headers(token)

    if csrf_case == "missing_header":
        headers.pop("X-Hobbix-CSRF")
    elif csrf_case == "invalid_header":
        headers["X-Hobbix-CSRF"] = "invalid"
    else:
        headers["Origin"] = "https://example.invalid"

    path = f"/posts/{post['id']}"

    if method == "PATCH":
        response = client.patch(
            path,
            json={"content": "不正な更新"},
            headers=headers,
        )
    else:
        response = client.delete(
            path,
            headers=headers,
        )

    assert response.status_code == 403
    assert count_posts() == 1

    with TestingSessionLocal() as db:
        stored = db.get(Post, UUID(post["id"]))

        assert stored is not None
        assert stored.content == post["content"]


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"hobby_label": None},
        {"content": None},
        {"hobby_label": " "},
        {"content": " "},
        {"hobby_label": "あ" * 51},
        {"content": "あ" * 501},
        {"content": "投稿\x00本文"},
        {"id": str(uuid4())},
        {"author_user_id": str(uuid4())},
        {"is_mine": False},
        {"likes": 100},
    ],
)
def test_update_rejects_invalid_payload(
    client: TestClient,
    payload: dict[str, object],
) -> None:
    _, token = make_session()
    post = create_test_post(client, token)

    response = client.patch(
        f"/posts/{post['id']}",
        json=payload,
        headers=make_headers(token),
    )

    assert response.status_code == 422

    with TestingSessionLocal() as db:
        stored = db.get(Post, UUID(post["id"]))

        assert stored is not None
        assert stored.hobby_label == post["hobby_label"]
        assert stored.content == post["content"]


@pytest.mark.parametrize("method", ["PATCH", "DELETE"])
def test_mutation_rejects_invalid_uuid(
    client: TestClient,
    method: str,
) -> None:
    _, token = make_session()

    path = "/posts/not-a-uuid"

    if method == "PATCH":
        response = client.patch(
            path,
            json={"content": "更新"},
            headers=make_headers(token),
        )
    else:
        response = client.delete(
            path,
            headers=make_headers(token),
        )

    assert response.status_code == 422


def test_delete_post_cannot_be_repeated(
    client: TestClient,
) -> None:
    _, token = make_session()
    post = create_test_post(client, token)

    path = f"/posts/{post['id']}"

    first = client.delete(
        path,
        headers=make_headers(token),
    )

    second = client.delete(
        path,
        headers=make_headers(token),
    )

    assert first.status_code == 204
    assert second.status_code == 404
    assert count_posts() == 0
