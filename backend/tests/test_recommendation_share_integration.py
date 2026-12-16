from uuid import UUID

import pytest
from conftest import TestingSessionLocal
from fastapi.testclient import TestClient
from test_post_creation import NOW, make_headers, make_session
from test_post_read import (
    PUBLIC_FIELDS,
    create_test_post,
    read_headers,
)
from test_recommendation_share_api import (
    PATH,
    make_payload,
    seed_history,
)
from test_recommendation_sharing import make_candidate

from app.models.recommendation_history import RecommendationHistory
from app.services import session_service

EXPECTED_SHARED = {
    "candidate_id": 1,
    "name": "ボルダリング",
    "domain": "スポーツ",
}


@pytest.fixture(autouse=True)
def fixed_clock(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        session_service,
        "_utc_now",
        lambda: NOW,
    )


def create_shared_post(
    client: TestClient,
) -> tuple[UUID, str, dict]:
    user_id, token = make_session()
    history_id = seed_history(user_id)

    response = client.post(
        PATH,
        json=make_payload(history_id),
        headers=make_headers(token),
    )

    assert response.status_code == 201

    return history_id, token, response.json()


@pytest.mark.parametrize(
    "endpoint",
    [
        "list",
        "feed",
        "detail",
    ],
)
def test_shared_and_normal_post_reads(
    client: TestClient,
    endpoint: str,
) -> None:
    _, owner_token, shared = create_shared_post(client)
    _, viewer_token = make_session()

    normal = create_test_post(
        client,
        owner_token,
        hobby_label="音楽",
    )

    headers = read_headers(viewer_token)

    if endpoint == "detail":
        items = []

        for post in [shared, normal]:
            response = client.get(
                f"/posts/{post['id']}",
                headers=headers,
            )

            assert response.status_code == 200
            items.append(response.json())

    else:
        path = "/posts/feed" if endpoint == "feed" else "/posts"

        response = client.get(
            path,
            headers=headers,
        )

        assert response.status_code == 200

        data = response.json()

        items = data["items"] if endpoint == "feed" else data

    posts = {post["id"]: post for post in items}

    assert len(posts) == 2

    assert posts[shared["id"]]["shared_recommendation"] == EXPECTED_SHARED

    assert posts[normal["id"]]["shared_recommendation"] is None

    for post in posts.values():
        assert set(post) == PUBLIC_FIELDS
        assert post["is_mine"] is False


def test_shared_post_update_preserves_snapshot(
    client: TestClient,
) -> None:
    _, token, post = create_shared_post(client)

    response = client.patch(
        f"/posts/{post['id']}",
        json={
            "content": "編集後の投稿です。",
            "hobby_label": "アウトドア",
        },
        headers=make_headers(token),
    )

    assert response.status_code == 200

    data = response.json()

    assert data["content"] == "編集後の投稿です。"
    assert data["hobby_label"] == "アウトドア"
    assert data["shared_recommendation"] == EXPECTED_SHARED


def test_shared_post_supports_likes(
    client: TestClient,
) -> None:
    _, _, post = create_shared_post(client)
    _, viewer_token = make_session()

    path = f"/posts/{post['id']}"

    for method, count, is_liked in [
        ("PUT", 1, True),
        ("DELETE", 0, False),
    ]:
        response = client.request(
            method,
            f"{path}/like",
            headers=make_headers(viewer_token),
        )

        assert response.status_code == 200
        assert response.json()["like_count"] == count
        assert response.json()["is_liked"] is is_liked

        detail = client.get(
            path,
            headers=read_headers(viewer_token),
        )

        assert detail.status_code == 200

        data = detail.json()

        assert data["like_count"] == count
        assert data["is_liked"] is is_liked
        assert data["shared_recommendation"] == EXPECTED_SHARED


def test_shared_snapshot_survives_history_changes(
    client: TestClient,
) -> None:
    history_id, owner_token, post = create_shared_post(client)
    _, viewer_token = make_session()

    path = f"/posts/{post['id']}"

    with TestingSessionLocal.begin() as db:
        history = db.get(
            RecommendationHistory,
            history_id,
        )

        assert history is not None

        history.recommendations = [
            {
                **make_candidate(),
                "name": "変更された候補名",
            },
        ]

    response = client.get(
        path,
        headers=read_headers(viewer_token),
    )

    assert response.status_code == 200
    assert response.json()["shared_recommendation"] == EXPECTED_SHARED

    response = client.delete(
        f"/recommendation-history/{history_id}",
        headers=make_headers(owner_token),
    )

    assert response.status_code == 204

    response = client.get(
        path,
        headers=read_headers(viewer_token),
    )

    assert response.status_code == 200
    assert response.json()["shared_recommendation"] == EXPECTED_SHARED

    with TestingSessionLocal() as db:
        assert (
            db.get(
                RecommendationHistory,
                history_id,
            )
            is None
        )


def test_feed_can_filter_shared_posts(
    client: TestClient,
) -> None:
    _, owner_token, shared = create_shared_post(client)

    create_test_post(
        client,
        owner_token,
        hobby_label="音楽",
    )

    response = client.get(
        "/posts/feed",
        params={
            "hobby_label": "スポーツ",
        },
        headers=read_headers(owner_token),
    )

    assert response.status_code == 200

    items = response.json()["items"]

    assert len(items) == 1
    assert items[0]["id"] == shared["id"]
    assert items[0]["shared_recommendation"] == EXPECTED_SHARED
