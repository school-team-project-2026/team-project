from datetime import datetime, timedelta
from uuid import UUID, uuid4

import pytest
from conftest import TestingSessionLocal
from fastapi.testclient import TestClient
from test_interest_item_security import (
    NOW,
    make_headers,
    make_session,
)

from app.models import RecommendationHistory
from app.services import session_service


@pytest.fixture(autouse=True)
def fixed_clock(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        session_service,
        "_utc_now",
        lambda: NOW,
    )


def seed_history(
    user_id: UUID,
    interest_text: str = "ジャズ",
    created_at: datetime = NOW,
) -> UUID:
    with TestingSessionLocal() as db:
        history = RecommendationHistory(
            user_id=user_id,
            interest_text=interest_text,
            liked_aspects=None,
            analysis={
                "summary": "推薦候補を検索しました。",
                "features": [],
                "basis": "general_characteristics",
            },
            recommendations=[],
            schema_version=1,
            created_at=created_at,
        )

        db.add(history)
        db.commit()

        return history.id


def test_list_own_histories_only(
    client: TestClient,
) -> None:
    owner_id, issued = make_session()
    other_id, _ = make_session()

    older_id = seed_history(
        owner_id,
        "音楽",
        NOW - timedelta(days=1),
    )

    first_id = seed_history(owner_id, "ジャズ")
    second_id = seed_history(owner_id, "クラシック")

    other_history_id = seed_history(
        other_id,
        "他ユーザーの趣味",
    )

    response = client.get(
        "/recommendation-history",
        headers=make_headers(issued.token),
    )

    assert response.status_code == 200

    items = response.json()

    expected_ids = [
        *sorted(
            [str(first_id), str(second_id)],
            reverse=True,
        ),
        str(older_id),
    ]

    assert [item["id"] for item in items] == expected_ids

    assert str(other_history_id) not in expected_ids
    assert all("user_id" not in item for item in items)


def test_list_empty_histories(
    client: TestClient,
) -> None:
    _, issued = make_session()

    response = client.get(
        "/recommendation-history",
        headers=make_headers(issued.token),
    )

    assert response.status_code == 200
    assert response.json() == []


def test_list_pagination(
    client: TestClient,
) -> None:
    user_id, issued = make_session()

    oldest_id = seed_history(
        user_id,
        "読書",
        NOW - timedelta(days=2),
    )
    middle_id = seed_history(
        user_id,
        "映画",
        NOW - timedelta(days=1),
    )
    newest_id = seed_history(user_id, "ジャズ")

    headers = make_headers(issued.token)

    first_page = client.get(
        "/recommendation-history",
        headers=headers,
        params={"limit": 2, "offset": 0},
    )

    second_page = client.get(
        "/recommendation-history",
        headers=headers,
        params={"limit": 2, "offset": 2},
    )

    assert first_page.status_code == 200
    assert second_page.status_code == 200

    assert [item["id"] for item in first_page.json()] == [
        str(newest_id),
        str(middle_id),
    ]

    assert [item["id"] for item in second_page.json()] == [
        str(oldest_id),
    ]


@pytest.mark.parametrize(
    "params",
    [
        {"limit": 0},
        {"limit": 101},
        {"offset": -1},
        {"offset": 2_147_483_648},
        {"limit": "invalid"},
    ],
)
def test_invalid_pagination(
    client: TestClient,
    params: dict,
) -> None:
    _, issued = make_session()

    response = client.get(
        "/recommendation-history",
        headers=make_headers(issued.token),
        params=params,
    )

    assert response.status_code == 422


def test_get_own_history(
    client: TestClient,
) -> None:
    user_id, issued = make_session()
    history_id = seed_history(user_id)

    response = client.get(
        f"/recommendation-history/{history_id}",
        headers=make_headers(issued.token),
    )

    assert response.status_code == 200
    assert response.json()["id"] == str(history_id)
    assert response.json()["interest_text"] == "ジャズ"
    assert response.json()["recommendations"] == []
    assert "user_id" not in response.json()
    assert response.headers["Cache-Control"] == "no-store"


@pytest.mark.parametrize("method", ["GET", "DELETE"])
def test_other_users_history_is_not_accessible(
    client: TestClient,
    method: str,
) -> None:
    owner_id, owner_session = make_session()
    _, other_session = make_session()

    history_id = seed_history(owner_id)

    response = client.request(
        method,
        f"/recommendation-history/{history_id}",
        headers=make_headers(other_session.token),
    )

    assert response.status_code == 404

    # 他ユーザーの操作後も元の所有者は取得できる。
    owner_response = client.get(
        f"/recommendation-history/{history_id}",
        headers=make_headers(owner_session.token),
    )

    assert owner_response.status_code == 200


@pytest.mark.parametrize("method", ["GET", "DELETE"])
def test_missing_history_returns_404(
    client: TestClient,
    method: str,
) -> None:
    _, issued = make_session()

    response = client.request(
        method,
        f"/recommendation-history/{uuid4()}",
        headers=make_headers(issued.token),
    )

    assert response.status_code == 404


def test_delete_own_history(
    client: TestClient,
) -> None:
    user_id, issued = make_session()
    history_id = seed_history(user_id)

    headers = make_headers(issued.token)
    url = f"/recommendation-history/{history_id}"

    response = client.delete(url, headers=headers)

    assert response.status_code == 204
    assert response.content == b""

    detail = client.get(url, headers=headers)

    assert detail.status_code == 404

    with TestingSessionLocal() as db:
        assert (
            db.get(
                RecommendationHistory,
                history_id,
            )
            is None
        )


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/recommendation-history"),
        ("GET", f"/recommendation-history/{uuid4()}"),
        ("DELETE", f"/recommendation-history/{uuid4()}"),
    ],
)
def test_history_management_requires_authentication(
    client: TestClient,
    method: str,
    path: str,
) -> None:
    response = client.request(
        method,
        path,
        headers=make_headers(),
    )

    assert response.status_code == 401


def test_delete_history_requires_csrf(
    client: TestClient,
) -> None:
    user_id, issued = make_session()
    history_id = seed_history(user_id)

    response = client.delete(
        f"/recommendation-history/{history_id}",
        headers={
            "Cookie": f"hobbix_session={issued.token}",
        },
    )

    assert response.status_code == 403

    with TestingSessionLocal() as db:
        assert (
            db.get(
                RecommendationHistory,
                history_id,
            )
            is not None
        )


@pytest.mark.parametrize("method", ["GET", "DELETE"])
def test_invalid_history_id(
    client: TestClient,
    method: str,
) -> None:
    _, issued = make_session()

    response = client.request(
        method,
        "/recommendation-history/invalid-uuid",
        headers=make_headers(issued.token),
    )

    assert response.status_code == 422
