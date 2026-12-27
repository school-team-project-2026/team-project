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


def test_multi_user_post_lifecycle(
    client: TestClient,
) -> None:
    _, owner_token = make_session()
    _, viewer_token = make_session()

    # 1. ユーザーAが投稿する。
    original = create_test_post(
        client,
        owner_token,
        hobby_label="音楽",
        content="ジャズが好きです。",
    )

    post_id = original["id"]
    path = f"/posts/{post_id}"

    # 2. ユーザーBが投稿を閲覧する。
    viewer_list = client.get(
        "/posts",
        headers=read_headers(viewer_token),
    )

    assert viewer_list.status_code == 200

    assert len(viewer_list.json()) == 1
    assert viewer_list.json()[0]["id"] == post_id
    assert viewer_list.json()[0]["is_mine"] is False

    # 3. ユーザーBによる不正編集を拒否する。
    unauthorized_update = client.patch(
        path,
        json={"content": "不正な編集"},
        headers=make_headers(viewer_token),
    )

    assert unauthorized_update.status_code == 404

    # 4. ユーザーAが投稿を編集する。
    update = client.patch(
        path,
        json={
            "content": "最近はクラシックも聴いています。",
        },
        headers=make_headers(owner_token),
    )

    assert update.status_code == 200
    assert update.json()["is_mine"] is True

    assert update.json()["created_at"] == original["created_at"]

    # 5. ユーザーBにも編集内容が反映される。
    viewer_detail = client.get(
        path,
        headers=read_headers(viewer_token),
    )

    assert viewer_detail.status_code == 200

    assert viewer_detail.json()["content"] == ("最近はクラシックも聴いています。")

    assert viewer_detail.json()["is_mine"] is False

    # 6. ユーザーBによる不正削除を拒否する。
    unauthorized_delete = client.delete(
        path,
        headers=make_headers(viewer_token),
    )

    assert unauthorized_delete.status_code == 404

    # 7. ユーザーAが削除する。
    delete = client.delete(
        path,
        headers=make_headers(owner_token),
    )

    assert delete.status_code == 204
    assert delete.content == b""

    # 8. 両ユーザーから取得できなくなる。
    for token in [owner_token, viewer_token]:
        detail = client.get(
            path,
            headers=read_headers(token),
        )

        assert detail.status_code == 404

        listing = client.get(
            "/posts",
            headers=read_headers(token),
        )

        assert listing.status_code == 200
        assert listing.json() == []
