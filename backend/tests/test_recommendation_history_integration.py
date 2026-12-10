from unittest.mock import Mock

import pytest
from conftest import TestingSessionLocal, override_get_db
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from test_interest_item_security import (
    NOW,
    make_headers,
    make_session,
)
from test_recommendations_api_integration import (
    FakeEmbeddingProvider,
    FakeExtractor,
    make_candidate,
)

from app.main import app
from app.models import RecommendationHistory
from app.routers.recommendations import get_session
from app.services import session_service


@pytest.fixture
def history_dependencies(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
):
    monkeypatch.setattr(
        session_service,
        "_utc_now",
        lambda: NOW,
    )

    monkeypatch.setitem(
        app.dependency_overrides,
        get_session,
        override_get_db,
    )

    with TestingSessionLocal() as db:
        db.add_all(
            [
                make_candidate(
                    16,
                    "ジャズ鑑賞",
                    "music",
                    ["listen"],
                ),
                make_candidate(
                    17,
                    "バンドでの合奏",
                    "music",
                    ["perform"],
                ),
                make_candidate(
                    7,
                    "ボルダリング",
                    "sports",
                    ["participate"],
                ),
            ]
        )

        db.commit()

    extractor = Mock(wraps=FakeExtractor())
    extractor_factory = Mock(return_value=extractor)

    monkeypatch.setattr(
        "app.routers.recommendations.get_cached_extractor",
        extractor_factory,
    )

    monkeypatch.setattr(
        "app.routers.recommendations.get_embedding_provider",
        FakeEmbeddingProvider,
    )

    return extractor, extractor_factory


@pytest.mark.parametrize(
    ("reason", "basis"),
    [
        (
            "楽器の掛け合いが好き",
            "user_comment",
        ),
        (
            None,
            "general_characteristics",
        ),
    ],
)
def test_recommendation_history_full_pipeline(
    client: TestClient,
    history_dependencies,
    reason: str | None,
    basis: str,
) -> None:
    extractor, extractor_factory = history_dependencies

    user_id, issued = make_session()

    headers = make_headers(issued.token)

    response = client.post(
        "/recommendation-history",
        headers=headers,
        json={
            "interest_text": "ジャズ",
            "liked_aspects": reason,
        },
    )

    assert response.status_code == 201

    body = response.json()

    assert body["analysis"]["basis"] == basis

    assert "ジャズ鑑賞" in [item["name"] for item in body["recommendations"]]

    if reason is None:
        extractor_factory.assert_not_called()
    else:
        extractor.extract.assert_called_once()

        assert extractor.extract.call_args.kwargs["comment"] == reason

    detail = client.get(
        f"/recommendation-history/{body['id']}",
        headers=headers,
    )

    assert detail.status_code == 200
    assert detail.json() == body

    with TestingSessionLocal() as db:
        history = db.scalar(select(RecommendationHistory))

        assert history is not None
        assert history.user_id == user_id
        assert history.analysis == body["analysis"]
        assert history.recommendations == body["recommendations"]


def test_legacy_recommendation_does_not_save_history(
    client: TestClient,
    history_dependencies,
) -> None:
    response = client.post(
        "/recommendations",
        json={
            "interest_text": "ジャズ",
        },
    )

    assert response.status_code == 200

    assert "id" not in response.json()

    with TestingSessionLocal() as db:
        count = db.scalar(select(func.count()).select_from(RecommendationHistory))

        assert count == 0
