import pytest
from fastapi.testclient import TestClient
from test_post_creation import NOW, make_headers, make_session
from test_post_read import create_test_post, read_headers

from app.services import session_service


@pytest.fixture(autouse=True)
def fixed_clock(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        session_service,
        "_utc_now",
        lambda: NOW,
    )


def test_created_post_has_empty_like_state(
    client: TestClient,
) -> None:
    _, token = make_session()

    post = create_test_post(client, token)

    assert post["like_count"] == 0
    assert post["is_liked"] is False


@pytest.mark.parametrize(
    "endpoint",
    [
        "list",
        "feed",
        "detail",
    ],
)
def test_post_read_returns_viewer_specific_like_state(
    client: TestClient,
    endpoint: str,
) -> None:
    _, author_token = make_session()
    _, reader_token = make_session()
    _, another_token = make_session()

    post = create_test_post(
        client,
        author_token,
    )

    other_post = create_test_post(
        client,
        author_token,
        content="いいねされていない投稿",
    )

    for token in [reader_token, another_token]:
        response = client.put(
            f"/posts/{post['id']}/like",
            headers=make_headers(token),
        )

        assert response.status_code == 200

    urls = {
        "list": "/posts",
        "feed": "/posts/feed",
        "detail": f"/posts/{post['id']}",
    }

    for token, expected_liked in [
        (author_token, False),
        (reader_token, True),
    ]:
        response = client.get(
            urls[endpoint],
            headers=read_headers(token),
        )

        assert response.status_code == 200

        data = response.json()

        if endpoint == "detail":
            item = data
        else:
            items = data["items"] if endpoint == "feed" else data

            posts = {item["id"]: item for item in items}

            item = posts[post["id"]]

            assert posts[other_post["id"]]["like_count"] == 0
            assert posts[other_post["id"]]["is_liked"] is False

        assert item["like_count"] == 2
        assert item["is_liked"] is expected_liked


def test_updated_post_preserves_like_state(
    client: TestClient,
) -> None:
    _, author_token = make_session()
    _, reader_token = make_session()

    post = create_test_post(client, author_token)

    for token in [author_token, reader_token]:
        response = client.put(
            f"/posts/{post['id']}/like",
            headers=make_headers(token),
        )

        assert response.status_code == 200

    response = client.patch(
        f"/posts/{post['id']}",
        json={"content": "編集後の本文"},
        headers=make_headers(author_token),
    )

    assert response.status_code == 200

    updated = response.json()

    assert updated["content"] == "編集後の本文"
    assert updated["like_count"] == 2
    assert updated["is_liked"] is True


def test_post_read_reflects_unlike(
    client: TestClient,
) -> None:
    _, author_token = make_session()
    _, reader_token = make_session()

    post = create_test_post(client, author_token)

    url = f"/posts/{post['id']}"

    liked = client.put(
        f"{url}/like",
        headers=make_headers(reader_token),
    )

    assert liked.status_code == 200

    before = client.get(
        url,
        headers=read_headers(reader_token),
    )

    assert before.status_code == 200
    assert before.json()["like_count"] == 1
    assert before.json()["is_liked"] is True

    unliked = client.delete(
        f"{url}/like",
        headers=make_headers(reader_token),
    )

    assert unliked.status_code == 200

    after = client.get(
        url,
        headers=read_headers(reader_token),
    )

    assert after.status_code == 200
    assert after.json()["like_count"] == 0
    assert after.json()["is_liked"] is False
