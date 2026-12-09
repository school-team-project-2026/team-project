from conftest import TestingSessionLocal
from fastapi.testclient import TestClient

from app.core.auth_http import (
    CSRF_HEADER_NAME,
    CSRF_HEADER_VALUE,
    SESSION_COOKIE_NAME,
)
from app.core.config import settings
from app.models import User
from app.services.session_service import create_session


def test_create_and_list_interest_items(
    client: TestClient,
) -> None:
    with TestingSessionLocal.begin() as db:
        user = User(display_name="Hobbix User")
        db.add(user)
        db.flush()

        issued = create_session(db, user.id)

    headers = {
        "Cookie": f"{SESSION_COOKIE_NAME}={issued.token}",
        "Origin": settings.frontend_origin,
        CSRF_HEADER_NAME: CSRF_HEADER_VALUE,
    }

    payload = {
        "name": "ブルーアーカイブ",
        "category": "game",
        "comment": "世界観とキャラクター同士の関係性が好き",
    }

    create_response = client.post(
        "/interest-items",
        json=payload,
        headers=headers,
    )

    assert create_response.status_code == 201

    created_item = create_response.json()

    assert created_item["name"] == payload["name"]
    assert created_item["category"] == payload["category"]
    assert created_item["comment"] == payload["comment"]
    assert isinstance(created_item["id"], int)
    assert created_item["created_at"] is not None

    assert create_response.headers["cache-control"] == "no-store"

    list_response = client.get(
        "/interest-items",
        headers=headers,
    )

    assert list_response.status_code == 200
    assert list_response.headers["cache-control"] == "no-store"

    items = list_response.json()

    assert len(items) == 1
    assert items[0]["id"] == created_item["id"]
    assert items[0]["name"] == payload["name"]
