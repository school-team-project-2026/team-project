import json

import pytest
from fastapi.testclient import TestClient
from test_post_creation import NOW, make_headers, make_session
from test_post_read import create_test_post
from test_post_security import snapshot_posts

from app.services import session_service


@pytest.fixture(autouse=True)
def fixed_clock(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        session_service,
        "_utc_now",
        lambda: NOW,
    )


@pytest.mark.parametrize("method", ["POST", "PATCH"])
@pytest.mark.parametrize(
    "invalid_payload",
    [
        {"content": "\ud800"},
        {"content": "\udc00"},
        {"hobby_label": "\ud800"},
        {"\ud800": "invalid field"},
    ],
)
def test_post_rejects_invalid_unicode(
    client: TestClient,
    method: str,
    invalid_payload: dict[str, str],
) -> None:
    _, token = make_session()

    original = create_test_post(client, token)
    before = snapshot_posts()

    if method == "POST":
        path = "/posts"
        payload = {
            "hobby_label": "音楽",
            "content": "投稿本文",
            **invalid_payload,
        }

    else:
        path = f"/posts/{original['id']}"
        payload = invalid_payload

    headers = make_headers(token)
    headers["Content-Type"] = "application/json"

    # JSON中にエスケープされた不正サロゲートを送信する。
    response = client.request(
        method,
        path,
        content=json.dumps(
            payload,
            ensure_ascii=True,
        ),
        headers=headers,
    )

    assert response.status_code == 422
    assert response.headers["Cache-Control"] == "no-store"
    assert response.headers["Referrer-Policy"] == "no-referrer"

    # 応答がUTF-8のJSONとして読み取れることも確認する。
    response.content.decode("utf-8")

    assert isinstance(response.json()["detail"], list)

    assert snapshot_posts() == before


def test_post_accepts_valid_unicode(
    client: TestClient,
) -> None:
    _, token = make_session()

    response = client.post(
        "/posts",
        json={
            "hobby_label": "音楽🎵",
            "content": "ジャズが好きです。\nピアノも好きです🎹",
        },
        headers=make_headers(token),
    )

    assert response.status_code == 201

    assert response.json()["hobby_label"] == "音楽🎵"

    assert response.json()["content"] == ("ジャズが好きです。\nピアノも好きです🎹")


def test_post_preserves_normal_validation_response(
    client: TestClient,
) -> None:
    _, token = make_session()

    response = client.post(
        "/posts",
        json={
            "hobby_label": "音楽",
            "content": "",
        },
        headers=make_headers(token),
    )

    assert response.status_code == 422

    errors = response.json()["detail"]

    assert isinstance(errors, list)

    assert any(error.get("loc") == ["body", "content"] for error in errors)

    assert response.headers["Cache-Control"] == "no-store"
