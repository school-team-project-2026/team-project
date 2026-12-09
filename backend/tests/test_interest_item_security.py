from datetime import UTC, datetime, timedelta
from uuid import UUID

import pytest
from conftest import TestingSessionLocal
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.auth_http import (
    CSRF_HEADER_NAME,
    CSRF_HEADER_VALUE,
    SESSION_COOKIE_NAME,
)
from app.core.config import settings
from app.core.tokens import generate_token
from app.models import InterestItem, User, UserSession
from app.services import session_service
from app.services.session_service import (
    SESSION_IDLE_TIMEOUT,
    IssuedSession,
    create_session,
)

NOW = datetime(2026, 12, 9, 0, 0, tzinfo=UTC)

PAYLOAD = {
    "name": "ブルーアーカイブ",
    "category": "game",
    "comment": "世界観が好き",
}


@pytest.fixture(autouse=True)
def fixed_clock(monkeypatch):
    monkeypatch.setattr(
        session_service,
        "_utc_now",
        lambda: NOW,
    )


def make_session(
    display_name: str = "Hobbix User",
) -> tuple[UUID, IssuedSession]:
    with TestingSessionLocal.begin() as db:
        user = User(display_name=display_name)
        db.add(user)
        db.flush()

        issued = create_session(db, user.id)

        return user.id, issued


def make_headers(
    token: str | None = None,
) -> dict[str, str]:
    headers = {
        "Origin": settings.frontend_origin,
        CSRF_HEADER_NAME: CSRF_HEADER_VALUE,
    }

    if token is not None:
        headers["Cookie"] = f"{SESSION_COOKIE_NAME}={token}"

    return headers


def count_interest_items() -> int:
    with TestingSessionLocal() as db:
        return db.scalar(select(func.count()).select_from(InterestItem)) or 0


def assert_private_response(response) -> None:
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["referrer-policy"] == "no-referrer"


def test_interest_items_are_isolated_by_owner(
    client: TestClient,
) -> None:
    first_user_id, first_session = make_session("User A")
    second_user_id, second_session = make_session("User B")

    first_headers = make_headers(first_session.token)
    second_headers = make_headers(second_session.token)

    empty_response = client.get(
        "/interest-items",
        headers=first_headers,
    )

    assert empty_response.status_code == 200
    assert empty_response.json() == []

    # User AがUser BのIDを指定して登録を試みる
    first_response = client.post(
        "/interest-items",
        json={
            **PAYLOAD,
            "user_id": str(second_user_id),
        },
        headers=first_headers,
    )

    assert first_response.status_code == 201

    first_item_id = first_response.json()["id"]

    second_response = client.post(
        "/interest-items",
        json={
            **PAYLOAD,
            "name": "映画鑑賞",
        },
        headers=second_headers,
    )

    assert second_response.status_code == 201

    second_item_id = second_response.json()["id"]

    # User AがUser BのIDを指定して一覧取得を試みる
    first_list = client.get(
        "/interest-items",
        params={"user_id": str(second_user_id)},
        headers=first_headers,
    )

    second_list = client.get(
        "/interest-items",
        headers=second_headers,
    )

    assert first_list.status_code == 200
    assert second_list.status_code == 200

    assert [item["id"] for item in first_list.json()] == [first_item_id]

    assert [item["id"] for item in second_list.json()] == [second_item_id]

    assert_private_response(first_list)
    assert_private_response(second_list)

    # DB上の所有者も確認
    with TestingSessionLocal() as db:
        first_item = db.get(InterestItem, first_item_id)
        second_item = db.get(InterestItem, second_item_id)

        assert first_item is not None
        assert second_item is not None

        assert first_item.user_id == first_user_id
        assert second_item.user_id == second_user_id


@pytest.mark.parametrize("method", ["GET", "POST"])
@pytest.mark.parametrize(
    "token_state",
    ["missing", "invalid", "unknown", "duplicate"],
)
def test_interest_items_reject_invalid_authentication(
    client: TestClient,
    method: str,
    token_state: str,
) -> None:
    headers = make_headers()

    if token_state == "invalid":
        headers = make_headers("invalid-token")

    elif token_state == "unknown":
        headers = make_headers(generate_token())

    elif token_state == "duplicate":
        _, issued = make_session()

        headers = make_headers(issued.token)
        headers["Cookie"] += f"; {SESSION_COOKIE_NAME}={issued.token}"

    response = client.request(
        method,
        "/interest-items",
        headers=headers,
        json=PAYLOAD if method == "POST" else None,
    )

    assert response.status_code == 401
    assert response.json() == {"detail": "Authentication required."}

    assert_private_response(response)
    assert count_interest_items() == 0


@pytest.mark.parametrize("method", ["GET", "POST"])
@pytest.mark.parametrize(
    "state",
    ["expired", "idle", "revoked", "inactive"],
)
def test_interest_items_reject_unavailable_session(
    client: TestClient,
    method: str,
    state: str,
) -> None:
    user_id, issued = make_session()

    with TestingSessionLocal.begin() as db:
        stored = db.get(
            UserSession,
            issued.session_id,
        )

        user = db.get(User, user_id)

        assert stored is not None
        assert user is not None

        if state == "expired":
            stored.expires_at = NOW

        elif state == "idle":
            stored.last_seen_at = NOW - SESSION_IDLE_TIMEOUT

        elif state == "revoked":
            stored.revoked_at = NOW

        elif state == "inactive":
            user.is_active = False

    response = client.request(
        method,
        "/interest-items",
        headers=make_headers(issued.token),
        json=PAYLOAD if method == "POST" else None,
    )

    assert response.status_code == 401

    assert_private_response(response)
    assert count_interest_items() == 0


@pytest.mark.parametrize(
    "case",
    [
        "missing_origin",
        "invalid_origin",
        "missing_header",
        "invalid_header",
    ],
)
def test_interest_items_reject_invalid_csrf(
    client: TestClient,
    case: str,
) -> None:
    _, issued = make_session()

    headers = make_headers(issued.token)

    if case == "missing_origin":
        headers.pop("Origin")

    elif case == "invalid_origin":
        headers["Origin"] = "https://invalid.example"

    elif case == "missing_header":
        headers.pop(CSRF_HEADER_NAME)

    elif case == "invalid_header":
        headers[CSRF_HEADER_NAME] = "invalid"

    response = client.post(
        "/interest-items",
        json=PAYLOAD,
        headers=headers,
    )

    assert response.status_code == 403

    assert_private_response(response)
    assert count_interest_items() == 0


def test_invalid_interest_item_preserves_transaction(
    client: TestClient,
    monkeypatch,
) -> None:
    _, issued = make_session()

    request_time = NOW + timedelta(minutes=10)

    monkeypatch.setattr(
        session_service,
        "_utc_now",
        lambda: request_time,
    )

    response = client.post(
        "/interest-items",
        json={
            **PAYLOAD,
            "name": "",
        },
        headers=make_headers(issued.token),
    )

    assert response.status_code == 422

    errors = response.json()["detail"]

    assert isinstance(errors, list)

    assert any(error["loc"] == ["body", "name"] for error in errors)

    assert_private_response(response)
    assert count_interest_items() == 0

    with TestingSessionLocal() as db:
        stored = db.get(
            UserSession,
            issued.session_id,
        )

        assert stored is not None

        assert (
            stored.last_seen_at.replace(
                tzinfo=UTC,
            )
            == NOW
        )


@pytest.mark.parametrize(
    "case",
    ["owner", "other", "missing", "anonymous"],
)
def test_get_interest_item_detail(
    client: TestClient,
    case: str,
) -> None:
    _, owner_session = make_session("Owner")
    _, other_session = make_session("Other User")

    created = client.post(
        "/interest-items",
        json=PAYLOAD,
        headers=make_headers(owner_session.token),
    )

    assert created.status_code == 201

    item = created.json()
    item_id = item["id"]

    headers = make_headers(owner_session.token)

    if case == "other":
        headers = make_headers(other_session.token)

    elif case == "missing":
        item_id += 1

    elif case == "anonymous":
        headers = make_headers()

    response = client.get(
        f"/interest-items/{item_id}",
        headers=headers,
    )

    if case == "owner":
        assert response.status_code == 200
        assert response.json() == item

    elif case == "anonymous":
        assert response.status_code == 401
        assert response.json() == {
            "detail": "Authentication required.",
        }

    else:
        assert response.status_code == 404
        assert response.json() == {
            "detail": "Interest item not found.",
        }

    assert_private_response(response)


@pytest.mark.parametrize(
    "item_id",
    [
        "0",
        "-1",
        "2147483648",
        "invalid",
    ],
)
def test_get_interest_item_rejects_invalid_id(
    client: TestClient,
    item_id: str,
) -> None:
    _, issued = make_session()

    response = client.get(
        f"/interest-items/{item_id}",
        headers=make_headers(issued.token),
    )

    assert response.status_code == 422

    assert any(
        error["loc"] == ["path", "item_id"] for error in response.json()["detail"]
    )

    assert_private_response(response)


def create_test_item(
    client: TestClient,
    token: str,
) -> dict:
    response = client.post(
        "/interest-items",
        json=PAYLOAD,
        headers=make_headers(token),
    )

    assert response.status_code == 201

    return response.json()


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        (
            {"name": "モンスターストライク"},
            {"name": "モンスターストライク"},
        ),
        (
            {"category": "RPG"},
            {"category": "RPG"},
        ),
        (
            {"comment": "  ストーリーが好き  "},
            {"comment": "ストーリーが好き"},
        ),
        (
            {
                "name": "映画鑑賞",
                "category": "movie",
                "comment": "映像表現が好き",
            },
            {
                "name": "映画鑑賞",
                "category": "movie",
                "comment": "映像表現が好き",
            },
        ),
    ],
)
def test_patch_interest_item(
    client: TestClient,
    changes: dict,
    expected: dict,
) -> None:
    _, issued = make_session()

    item = create_test_item(
        client,
        issued.token,
    )

    response = client.patch(
        f"/interest-items/{item['id']}",
        json=changes,
        headers=make_headers(issued.token),
    )

    assert response.status_code == 200

    assert response.json() == {
        **item,
        **expected,
    }

    assert_private_response(response)

    detail = client.get(
        f"/interest-items/{item['id']}",
        headers=make_headers(issued.token),
    )

    assert detail.status_code == 200
    assert detail.json() == response.json()


@pytest.mark.parametrize(
    "case",
    ["other", "missing", "anonymous"],
)
def test_patch_interest_item_rejects_unavailable_item(
    client: TestClient,
    case: str,
) -> None:
    _, owner = make_session("Owner")
    _, other = make_session("Other User")

    item = create_test_item(
        client,
        owner.token,
    )

    item_id = item["id"]
    headers = make_headers(owner.token)

    if case == "other":
        headers = make_headers(other.token)

    elif case == "missing":
        item_id += 1

    elif case == "anonymous":
        headers = make_headers()

    response = client.patch(
        f"/interest-items/{item_id}",
        json={"name": "変更後"},
        headers=headers,
    )

    if case == "anonymous":
        assert response.status_code == 401

    else:
        assert response.status_code == 404

        assert response.json() == {
            "detail": "Interest item not found.",
        }

    assert_private_response(response)

    detail = client.get(
        f"/interest-items/{item['id']}",
        headers=make_headers(owner.token),
    )

    assert detail.status_code == 200
    assert detail.json() == item


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"name": None},
        {"category": None},
        {"name": " "},
        {"category": " "},
        {"comment": " "},
        {"name": "a" * 201},
        {"category": "a" * 51},
        {"id": 999},
        {
            "user_id": "00000000-0000-0000-0000-000000000001",
        },
        {"created_at": "2026-12-09T00:00:00Z"},
    ],
)
def test_patch_interest_item_rejects_invalid_payload(
    client: TestClient,
    payload: dict,
) -> None:
    _, issued = make_session()

    item = create_test_item(
        client,
        issued.token,
    )

    response = client.patch(
        f"/interest-items/{item['id']}",
        json=payload,
        headers=make_headers(issued.token),
    )

    assert response.status_code == 422

    assert_private_response(response)

    detail = client.get(
        f"/interest-items/{item['id']}",
        headers=make_headers(issued.token),
    )

    assert detail.status_code == 200
    assert detail.json() == item


@pytest.mark.parametrize(
    "case",
    ["missing_header", "invalid_origin"],
)
def test_patch_interest_item_rejects_invalid_csrf(
    client: TestClient,
    case: str,
) -> None:
    _, issued = make_session()

    item = create_test_item(
        client,
        issued.token,
    )

    headers = make_headers(issued.token)

    if case == "missing_header":
        headers.pop(CSRF_HEADER_NAME)

    else:
        headers["Origin"] = "https://invalid.example"

    response = client.patch(
        f"/interest-items/{item['id']}",
        json={"name": "変更後"},
        headers=headers,
    )

    assert response.status_code == 403

    assert_private_response(response)

    detail = client.get(
        f"/interest-items/{item['id']}",
        headers=make_headers(issued.token),
    )

    assert detail.status_code == 200
    assert detail.json() == item


def test_delete_interest_item(
    client: TestClient,
) -> None:
    _, owner = make_session("Owner")
    _, other = make_session("Other User")

    target = create_test_item(
        client,
        owner.token,
    )

    remaining = create_test_item(
        client,
        owner.token,
    )

    other_item = create_test_item(
        client,
        other.token,
    )

    owner_headers = make_headers(owner.token)

    response = client.delete(
        f"/interest-items/{target['id']}",
        headers=owner_headers,
    )

    assert response.status_code == 204
    assert response.content == b""

    assert_private_response(response)

    # 削除済みデータは取得できない
    detail = client.get(
        f"/interest-items/{target['id']}",
        headers=owner_headers,
    )

    assert detail.status_code == 404

    # 本人の別の趣味は維持される
    owner_list = client.get(
        "/interest-items",
        headers=owner_headers,
    )

    assert owner_list.status_code == 200
    assert owner_list.json() == [remaining]

    # 他ユーザーの趣味も維持される
    other_list = client.get(
        "/interest-items",
        headers=make_headers(other.token),
    )

    assert other_list.status_code == 200
    assert other_list.json() == [other_item]

    # 削除済みIDへの再操作
    repeated = client.delete(
        f"/interest-items/{target['id']}",
        headers=owner_headers,
    )

    assert repeated.status_code == 404
    assert_private_response(repeated)


@pytest.mark.parametrize(
    "case",
    ["other", "missing", "anonymous"],
)
def test_delete_interest_item_rejects_unavailable_item(
    client: TestClient,
    case: str,
) -> None:
    _, owner = make_session("Owner")
    _, other = make_session("Other User")

    item = create_test_item(
        client,
        owner.token,
    )

    item_id = item["id"]
    headers = make_headers(owner.token)

    if case == "other":
        headers = make_headers(other.token)

    elif case == "missing":
        item_id += 1

    elif case == "anonymous":
        headers = make_headers()

    response = client.delete(
        f"/interest-items/{item_id}",
        headers=headers,
    )

    if case == "anonymous":
        assert response.status_code == 401

    else:
        assert response.status_code == 404

        assert response.json() == {
            "detail": "Interest item not found.",
        }

    assert_private_response(response)

    # 不正な削除操作によってデータが消えていないこと
    detail = client.get(
        f"/interest-items/{item['id']}",
        headers=make_headers(owner.token),
    )

    assert detail.status_code == 200
    assert detail.json() == item


@pytest.mark.parametrize(
    "case",
    ["missing_header", "invalid_origin"],
)
def test_delete_interest_item_rejects_invalid_csrf(
    client: TestClient,
    case: str,
) -> None:
    _, issued = make_session()

    item = create_test_item(
        client,
        issued.token,
    )

    headers = make_headers(issued.token)

    if case == "missing_header":
        headers.pop(CSRF_HEADER_NAME)

    else:
        headers["Origin"] = "https://invalid.example"

    response = client.delete(
        f"/interest-items/{item['id']}",
        headers=headers,
    )

    assert response.status_code == 403

    assert_private_response(response)

    detail = client.get(
        f"/interest-items/{item['id']}",
        headers=make_headers(issued.token),
    )

    assert detail.status_code == 200
    assert detail.json() == item


@pytest.mark.parametrize(
    "item_id",
    [
        "0",
        "-1",
        "2147483648",
        "invalid",
    ],
)
def test_delete_interest_item_rejects_invalid_id(
    client: TestClient,
    item_id: str,
) -> None:
    _, issued = make_session()

    response = client.delete(
        f"/interest-items/{item_id}",
        headers=make_headers(issued.token),
    )

    assert response.status_code == 422

    assert any(
        error["loc"] == ["path", "item_id"] for error in response.json()["detail"]
    )

    assert_private_response(response)


@pytest.mark.parametrize(
    "item_id",
    [
        "0",
        "-1",
        "2147483648",
        "invalid",
    ],
)
def test_patch_interest_item_rejects_invalid_id(
    client: TestClient,
    item_id: str,
) -> None:
    _, issued = make_session()

    response = client.patch(
        f"/interest-items/{item_id}",
        json={"name": "変更後"},
        headers=make_headers(issued.token),
    )

    assert response.status_code == 422

    assert any(
        error["loc"] == ["path", "item_id"] for error in response.json()["detail"]
    )

    assert_private_response(response)


def test_patch_interest_item_accepts_maximum_lengths(
    client: TestClient,
) -> None:
    _, issued = make_session()

    item = create_test_item(
        client,
        issued.token,
    )

    changes = {
        "name": "あ" * 200,
        "category": "a" * 50,
    }

    response = client.patch(
        f"/interest-items/{item['id']}",
        json=changes,
        headers=make_headers(issued.token),
    )

    assert response.status_code == 200

    assert response.json() == {
        **item,
        **changes,
    }

    assert_private_response(response)

    detail = client.get(
        f"/interest-items/{item['id']}",
        headers=make_headers(issued.token),
    )

    assert detail.status_code == 200
    assert detail.json() == response.json()


@pytest.mark.parametrize(
    "method",
    ["GET", "PATCH", "DELETE"],
)
@pytest.mark.parametrize(
    "state",
    [
        "expired",
        "idle",
        "revoked",
        "inactive",
        "duplicate",
    ],
)
def test_item_operations_reject_unavailable_session(
    client: TestClient,
    monkeypatch,
    method: str,
    state: str,
) -> None:
    user_id, issued = make_session()

    item = create_test_item(
        client,
        issued.token,
    )

    with TestingSessionLocal.begin() as db:
        stored = db.get(
            UserSession,
            issued.session_id,
        )

        user = db.get(User, user_id)

        assert stored is not None
        assert user is not None

        if state == "expired":
            stored.expires_at = NOW

        elif state == "idle":
            stored.last_seen_at = NOW - SESSION_IDLE_TIMEOUT

        elif state == "revoked":
            stored.revoked_at = NOW

        elif state == "inactive":
            user.is_active = False

        previous_last_seen = stored.last_seen_at.replace(tzinfo=UTC)

    monkeypatch.setattr(
        session_service,
        "_utc_now",
        lambda: NOW + timedelta(minutes=10),
    )

    headers = make_headers(issued.token)

    if state == "duplicate":
        headers["Cookie"] += f"; {SESSION_COOKIE_NAME}={issued.token}"

    response = client.request(
        method,
        f"/interest-items/{item['id']}",
        headers=headers,
        json=({"name": "不正な変更"} if method == "PATCH" else None),
    )

    assert response.status_code == 401

    assert response.json() == {
        "detail": "Authentication required.",
    }

    assert_private_response(response)

    with TestingSessionLocal() as db:
        stored_item = db.get(
            InterestItem,
            item["id"],
        )

        stored_session = db.get(
            UserSession,
            issued.session_id,
        )

        assert stored_item is not None
        assert stored_session is not None

        assert stored_item.name == item["name"]
        assert stored_item.category == item["category"]
        assert stored_item.comment == item["comment"]

        assert (
            stored_session.last_seen_at.replace(
                tzinfo=UTC,
            )
            == previous_last_seen
        )


@pytest.mark.parametrize(
    "method",
    ["PATCH", "DELETE"],
)
@pytest.mark.parametrize(
    "case",
    [
        "missing_origin",
        "invalid_header",
        "duplicate_origin",
        "duplicate_header",
    ],
)
def test_item_operations_reject_invalid_csrf(
    client: TestClient,
    method: str,
    case: str,
) -> None:
    _, issued = make_session()

    item = create_test_item(
        client,
        issued.token,
    )

    headers = make_headers(issued.token)

    if case == "missing_origin":
        headers.pop("Origin")

    elif case == "invalid_header":
        headers[CSRF_HEADER_NAME] = "invalid"

    request_headers = list(headers.items())

    if case == "duplicate_origin":
        request_headers.append(("Origin", settings.frontend_origin))

    elif case == "duplicate_header":
        request_headers.append((CSRF_HEADER_NAME, CSRF_HEADER_VALUE))

    response = client.request(
        method,
        f"/interest-items/{item['id']}",
        headers=request_headers,
        json=({"name": "不正な変更"} if method == "PATCH" else None),
    )

    assert response.status_code == 403

    assert_private_response(response)

    detail = client.get(
        f"/interest-items/{item['id']}",
        headers=make_headers(issued.token),
    )

    assert detail.status_code == 200
    assert detail.json() == item


@pytest.mark.parametrize(
    "method",
    ["GET", "PATCH", "DELETE"],
)
def test_item_operations_commit_session_activity(
    client: TestClient,
    monkeypatch,
    method: str,
) -> None:
    _, issued = make_session()

    item = create_test_item(
        client,
        issued.token,
    )

    request_time = NOW + timedelta(minutes=10)

    monkeypatch.setattr(
        session_service,
        "_utc_now",
        lambda: request_time,
    )

    response = client.request(
        method,
        f"/interest-items/{item['id']}",
        headers=make_headers(issued.token),
        json=({"name": "変更後"} if method == "PATCH" else None),
    )

    expected_status = 204 if method == "DELETE" else 200

    assert response.status_code == expected_status

    with TestingSessionLocal() as db:
        stored = db.get(
            UserSession,
            issued.session_id,
        )

        assert stored is not None

        assert (
            stored.last_seen_at.replace(
                tzinfo=UTC,
            )
            == request_time
        )

        assert (
            stored.expires_at.replace(
                tzinfo=UTC,
            )
            == issued.expires_at
        )


@pytest.mark.parametrize(
    "method",
    ["GET", "PATCH", "DELETE"],
)
def test_item_not_found_rolls_back_session_activity(
    client: TestClient,
    monkeypatch,
    method: str,
) -> None:
    _, issued = make_session()

    item = create_test_item(
        client,
        issued.token,
    )

    request_time = NOW + timedelta(minutes=10)

    monkeypatch.setattr(
        session_service,
        "_utc_now",
        lambda: request_time,
    )

    missing_id = item["id"] + 1

    response = client.request(
        method,
        f"/interest-items/{missing_id}",
        headers=make_headers(issued.token),
        json=({"name": "変更後"} if method == "PATCH" else None),
    )

    assert response.status_code == 404

    assert response.json() == {
        "detail": "Interest item not found.",
    }

    assert_private_response(response)

    with TestingSessionLocal() as db:
        stored_session = db.get(
            UserSession,
            issued.session_id,
        )

        stored_item = db.get(
            InterestItem,
            item["id"],
        )

        assert stored_session is not None
        assert stored_item is not None

        assert (
            stored_session.last_seen_at.replace(
                tzinfo=UTC,
            )
            == NOW
        )

        assert stored_item.name == item["name"]
        assert stored_item.category == item["category"]
        assert stored_item.comment == item["comment"]


@pytest.mark.parametrize(
    "method",
    ["GET", "PATCH", "DELETE"],
)
def test_item_commit_failure_rolls_back_changes(
    client: TestClient,
    monkeypatch,
    method: str,
) -> None:
    _, issued = make_session()

    item = create_test_item(
        client,
        issued.token,
    )

    request_time = NOW + timedelta(minutes=10)

    monkeypatch.setattr(
        session_service,
        "_utc_now",
        lambda: request_time,
    )

    def fail_commit(db: Session) -> None:
        # コミット直前の状態を確認する
        stored_session = db.get(
            UserSession,
            issued.session_id,
        )

        assert stored_session is not None

        assert (
            stored_session.last_seen_at.replace(
                tzinfo=UTC,
            )
            == request_time
        )

        stored_item = db.get(
            InterestItem,
            item["id"],
        )

        if method == "DELETE":
            assert stored_item is None

        elif method == "PATCH":
            assert stored_item is not None
            assert stored_item.name == "変更後"

        else:
            assert stored_item is not None
            assert stored_item.name == item["name"]

        raise RuntimeError("Forced commit failure")

    with monkeypatch.context() as patch:
        patch.setattr(
            Session,
            "commit",
            fail_commit,
        )

        with pytest.raises(
            RuntimeError,
            match="Forced commit failure",
        ):
            client.request(
                method,
                f"/interest-items/{item['id']}",
                headers=make_headers(issued.token),
                json=({"name": "変更後"} if method == "PATCH" else None),
            )

    # 別SessionからRollback後の状態を確認
    with TestingSessionLocal() as db:
        stored_session = db.get(
            UserSession,
            issued.session_id,
        )

        stored_item = db.get(
            InterestItem,
            item["id"],
        )

        assert stored_session is not None
        assert stored_item is not None

        assert (
            stored_session.last_seen_at.replace(
                tzinfo=UTC,
            )
            == NOW
        )

        assert stored_item.name == item["name"]
        assert stored_item.category == item["category"]
        assert stored_item.comment == item["comment"]


@pytest.mark.parametrize(
    "method",
    ["POST", "PATCH"],
)
@pytest.mark.parametrize(
    "field",
    ["name", "category", "comment"],
)
def test_interest_item_rejects_nul_character(
    client: TestClient,
    monkeypatch,
    method: str,
    field: str,
) -> None:
    _, issued = make_session()

    item = create_test_item(
        client,
        issued.token,
    )

    request_time = NOW + timedelta(minutes=10)

    monkeypatch.setattr(
        session_service,
        "_utc_now",
        lambda: request_time,
    )

    invalid_value = "before\x00after"

    payload = {
        **PAYLOAD,
        field: invalid_value,
    }

    if method == "POST":
        endpoint = "/interest-items"

    else:
        endpoint = f"/interest-items/{item['id']}"

        payload = {
            field: invalid_value,
        }

    response = client.request(
        method,
        endpoint,
        json=payload,
        headers=make_headers(issued.token),
    )

    assert response.status_code == 422

    assert any(error["loc"] == ["body", field] for error in response.json()["detail"])

    assert_private_response(response)

    assert count_interest_items() == 1

    with TestingSessionLocal() as db:
        stored_item = db.get(
            InterestItem,
            item["id"],
        )

        stored_session = db.get(
            UserSession,
            issued.session_id,
        )

        assert stored_item is not None
        assert stored_session is not None

        assert stored_item.name == item["name"]
        assert stored_item.category == item["category"]
        assert stored_item.comment == item["comment"]

        assert (
            stored_session.last_seen_at.replace(
                tzinfo=UTC,
            )
            == NOW
        )


@pytest.mark.parametrize(
    "extra_fields",
    [
        {},
        {"comment": None},
    ],
)
def test_create_interest_item_without_reason(
    client,
    extra_fields,
) -> None:
    _, issued = make_session()
    headers = make_headers(issued.token)

    response = client.post(
        "/interest-items",
        headers=headers,
        json={
            "name": "ターン制RPG",
            "category": "game",
            **extra_fields,
        },
    )

    assert response.status_code == 201

    item = response.json()

    assert item["comment"] is None

    detail = client.get(
        f"/interest-items/{item['id']}",
        headers=headers,
    )

    assert detail.status_code == 200
    assert detail.json()["comment"] is None


def test_clear_and_restore_interest_item_reason(client) -> None:
    _, issued = make_session()
    headers = make_headers(issued.token)

    item = create_test_item(client, issued.token)
    url = f"/interest-items/{item['id']}"

    response = client.patch(
        url,
        headers=headers,
        json={"comment": None},
    )

    assert response.status_code == 200
    assert response.json()["comment"] is None

    detail = client.get(url, headers=headers)

    assert detail.status_code == 200
    assert detail.json()["comment"] is None

    response = client.patch(
        url,
        headers=headers,
        json={"comment": "戦略を考えることが好き"},
    )

    assert response.status_code == 200
    assert response.json()["comment"] == "戦略を考えることが好き"

    detail = client.get(url, headers=headers)

    assert detail.status_code == 200
    assert detail.json()["comment"] == "戦略を考えることが好き"


def test_patch_preserves_omitted_reason(client) -> None:
    _, issued = make_session()
    headers = make_headers(issued.token)

    item = create_test_item(client, issued.token)

    response = client.patch(
        f"/interest-items/{item['id']}",
        headers=headers,
        json={"name": "新しい趣味名"},
    )

    assert response.status_code == 200
    assert response.json()["name"] == "新しい趣味名"
    assert response.json()["comment"] == item["comment"]


@pytest.mark.parametrize(
    ("length", "expected_status"),
    [
        (999, 201),
        (1000, 201),
        (1001, 422),
    ],
)
def test_create_interest_item_reason_length(
    client,
    length: int,
    expected_status: int,
) -> None:
    _, issued = make_session()

    response = client.post(
        "/interest-items",
        headers=make_headers(issued.token),
        json={
            "name": "音楽鑑賞",
            "category": "music",
            "comment": "あ" * length,
        },
    )

    assert response.status_code == expected_status

    if expected_status == 201:
        assert response.json()["comment"] == "あ" * length


def test_read_legacy_long_comment() -> None:
    from datetime import UTC, datetime

    from app.schemas.interest_item import InterestItemRead

    item = InterestItemRead(
        id=1,
        name="ターン制RPG",
        category="game",
        comment="あ" * 1500,
        created_at=datetime(2026, 12, 9, tzinfo=UTC),
    )

    assert item.comment == "あ" * 1500
