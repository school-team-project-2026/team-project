from uuid import UUID, uuid4

import pytest
from conftest import TestingSessionLocal
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from test_post_creation import NOW, make_headers, make_session
from test_recommendation_sharing import make_candidate

from app.models.post import Post
from app.models.recommendation_history import RecommendationHistory
from app.services import session_service

PATH = "/posts/recommendation-shares"


@pytest.fixture(autouse=True)
def fixed_clock(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        session_service,
        "_utc_now",
        lambda: NOW,
    )


def seed_history(
    user_id: UUID,
    *,
    recommendations: list[dict] | None = None,
    schema_version: int = 1,
) -> UUID:
    with TestingSessionLocal.begin() as db:
        history = RecommendationHistory(
            user_id=user_id,
            interest_text="非公開の趣味",
            liked_aspects="非公開の好きな理由",
            analysis={
                "summary": "非公開の分析結果",
                "features": ["非公開の特徴"],
                "basis": "user_comment",
            },
            recommendations=(
                [make_candidate()] if recommendations is None else recommendations
            ),
            schema_version=schema_version,
        )

        db.add(history)
        db.flush()

        return history.id


def make_payload(history_id: UUID) -> dict:
    return {
        "history_id": str(history_id),
        "candidate_id": 1,
        "content": "  今度挑戦してみたいです！  ",
    }


def count_posts() -> int:
    with TestingSessionLocal() as db:
        return (
            db.scalar(
                select(func.count()).select_from(Post),
            )
            or 0
        )


def test_create_recommendation_share(
    client: TestClient,
) -> None:
    user_id, token = make_session()
    history_id = seed_history(user_id)

    response = client.post(
        PATH,
        json=make_payload(history_id),
        headers=make_headers(token),
    )

    assert response.status_code == 201
    assert response.headers["Cache-Control"] == "no-store"
    assert response.headers["Referrer-Policy"] == "no-referrer"

    data = response.json()

    assert data["hobby_label"] == "スポーツ"
    assert data["content"] == "今度挑戦してみたいです！"
    assert data["like_count"] == 0
    assert data["is_liked"] is False
    assert data["is_mine"] is True
    assert data["shared_recommendation"] == {
        "candidate_id": 1,
        "name": "ボルダリング",
        "domain": "スポーツ",
    }

    with TestingSessionLocal() as db:
        stored = db.get(
            Post,
            UUID(data["id"]),
        )

        assert stored is not None
        assert stored.author_user_id == user_id
        assert stored.shared_candidate_id == 1
        assert stored.shared_candidate_name == "ボルダリング"
        assert stored.shared_candidate_domain == "スポーツ"

        assert (
            db.get(
                RecommendationHistory,
                history_id,
            )
            is not None
        )

    assert count_posts() == 1


@pytest.mark.parametrize(
    "case",
    [
        "other_user",
        "missing_history",
        "missing_candidate",
    ],
)
def test_rejects_unavailable_share(
    client: TestClient,
    case: str,
) -> None:
    owner_id, owner_token = make_session()
    _, other_token = make_session()

    history_id = seed_history(owner_id)
    token = owner_token

    if case == "other_user":
        token = other_token

    elif case == "missing_history":
        history_id = uuid4()

    payload = make_payload(history_id)

    if case == "missing_candidate":
        payload["candidate_id"] = 999

    response = client.post(
        PATH,
        json=payload,
        headers=make_headers(token),
    )

    assert response.status_code == 404
    assert response.json() == {
        "detail": "Recommendation not found.",
    }

    assert response.headers["Cache-Control"] == "no-store"
    assert count_posts() == 0


@pytest.mark.parametrize(
    ("version", "recommendations"),
    [
        (2, [make_candidate()]),
        (1, [make_candidate(), make_candidate()]),
    ],
)
def test_rejects_invalid_stored_recommendation(
    client: TestClient,
    version: int,
    recommendations: list[dict],
) -> None:
    user_id, token = make_session()

    history_id = seed_history(
        user_id,
        recommendations=recommendations,
        schema_version=version,
    )

    response = client.post(
        PATH,
        json=make_payload(history_id),
        headers=make_headers(token),
    )

    assert response.status_code == 409
    assert response.json() == {
        "detail": "Recommendation cannot be shared.",
    }

    assert count_posts() == 0


@pytest.mark.parametrize(
    ("missing_header", "expected_status"),
    [
        ("Cookie", 401),
        ("X-Hobbix-CSRF", 403),
    ],
)
def test_share_requires_authentication_and_csrf(
    client: TestClient,
    missing_header: str,
    expected_status: int,
) -> None:
    user_id, token = make_session()
    history_id = seed_history(user_id)

    headers = make_headers(token)
    del headers[missing_header]

    response = client.post(
        PATH,
        json=make_payload(history_id),
        headers=headers,
    )

    assert response.status_code == expected_status
    assert response.headers["Cache-Control"] == "no-store"
    assert count_posts() == 0


@pytest.mark.parametrize(
    "overrides",
    [
        {"history_id": "invalid"},
        {"candidate_id": True},
        {"name": "偽装した候補名"},
        {"content": "   "},
    ],
)
def test_share_rejects_invalid_payload(
    client: TestClient,
    overrides: dict,
) -> None:
    user_id, token = make_session()
    history_id = seed_history(user_id)

    payload = make_payload(history_id)
    payload.update(overrides)

    response = client.post(
        PATH,
        json=payload,
        headers=make_headers(token),
    )

    assert response.status_code == 422
    assert response.headers["Cache-Control"] == "no-store"
    assert count_posts() == 0
