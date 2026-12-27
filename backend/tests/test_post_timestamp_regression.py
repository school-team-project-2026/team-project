from datetime import UTC, datetime
from uuid import UUID

import pytest
from conftest import TestingSessionLocal
from fastapi.testclient import TestClient
from test_post_creation import NOW, make_headers, make_session
from test_post_read import create_test_post

from app.models.post import Post
from app.services import session_service


@pytest.fixture(autouse=True)
def fixed_clock(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        session_service,
        "_utc_now",
        lambda: NOW,
    )


def as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)

    return value.astimezone(UTC)


@pytest.mark.parametrize("update_method", ["api", "orm"])
def test_post_updated_at_never_moves_backward(
    client: TestClient,
    update_method: str,
) -> None:
    _, token = make_session()

    original = create_test_post(client, token)
    post_id = UUID(original["id"])

    # 時計の補正などで、DBに保存された日時よりも
    # 現在時刻が古い状態を疑似的に再現する。
    future_timestamp = datetime(
        2099,
        1,
        1,
        tzinfo=UTC,
    )

    with TestingSessionLocal.begin() as db:
        post = db.get(Post, post_id)

        assert post is not None

        post.updated_at = future_timestamp

    if update_method == "api":
        response = client.patch(
            f"/posts/{post_id}",
            json={"content": "変更後の投稿"},
            headers=make_headers(token),
        )

        assert response.status_code == 200

        data = response.json()

        assert (
            as_utc(
                datetime.fromisoformat(data["updated_at"]),
            )
            >= future_timestamp
        )

        assert data["created_at"] == original["created_at"]

    else:
        with TestingSessionLocal.begin() as db:
            post = db.get(Post, post_id)

            assert post is not None

            post.content = "変更後の投稿"

    with TestingSessionLocal() as db:
        post = db.get(Post, post_id)

        assert post is not None

        assert post.content == "変更後の投稿"

        assert as_utc(post.updated_at) >= future_timestamp
