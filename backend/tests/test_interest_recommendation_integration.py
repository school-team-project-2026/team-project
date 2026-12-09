from unittest.mock import Mock

import pytest
from conftest import TestingSessionLocal, override_get_db
from fastapi.testclient import TestClient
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
from app.routers.recommendations import get_session
from app.services import session_service


@pytest.fixture
def recommendation_dependencies(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
):
    """実DB・外部AIを使わずに連携を検証する。"""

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


def create_saved_interest(
    client: TestClient,
    headers: dict[str, str],
    reason: str | None,
) -> dict:
    response = client.post(
        "/interest-items",
        headers=headers,
        json={
            "name": "ジャズ",
            "category": "music",
            "comment": reason,
        },
    )

    assert response.status_code == 201

    return response.json()


def recommend_from_saved_interest(
    client: TestClient,
    headers: dict[str, str],
    item_id: int,
) -> dict:
    """Frontendが実施するAPI連携を再現する。"""

    detail = client.get(
        f"/interest-items/{item_id}",
        headers=headers,
    )

    assert detail.status_code == 200

    item = detail.json()

    response = client.post(
        "/recommendations",
        json={
            "interest_text": item["name"],
            "liked_aspects": item["comment"],
        },
    )

    assert response.status_code == 200

    return response.json()


@pytest.mark.parametrize(
    ("reason", "expected_basis"),
    [
        ("楽器の掛け合いが好き", "user_comment"),
        (None, "general_characteristics"),
    ],
)
def test_recommend_from_saved_interest(
    client: TestClient,
    recommendation_dependencies,
    reason: str | None,
    expected_basis: str,
) -> None:
    extractor, extractor_factory = recommendation_dependencies

    _, issued = make_session()
    headers = make_headers(issued.token)

    item = create_saved_interest(
        client,
        headers,
        reason,
    )

    result = recommend_from_saved_interest(
        client,
        headers,
        item["id"],
    )

    assert result["analysis"]["basis"] == expected_basis

    names = [candidate["name"] for candidate in result["recommendations"]]

    assert "ジャズ鑑賞" in names

    if reason is None:
        assert result["analysis"]["features"] == []
        extractor_factory.assert_not_called()
        extractor.extract.assert_not_called()
    else:
        extractor_factory.assert_called_once_with()
        extractor.extract.assert_called_once()

        assert extractor.extract.call_args.kwargs["name"] == "ジャズ"
        assert extractor.extract.call_args.kwargs["comment"] == reason


def test_recommend_uses_updated_reason(
    client: TestClient,
    recommendation_dependencies,
) -> None:
    extractor, _ = recommendation_dependencies

    _, issued = make_session()
    headers = make_headers(issued.token)

    item = create_saved_interest(
        client,
        headers,
        "以前の理由",
    )

    new_reason = "楽器同士の掛け合いが好き"

    updated = client.patch(
        f"/interest-items/{item['id']}",
        headers=headers,
        json={"comment": new_reason},
    )

    assert updated.status_code == 200

    result = recommend_from_saved_interest(
        client,
        headers,
        item["id"],
    )

    assert result["analysis"]["basis"] == "user_comment"

    extractor.extract.assert_called_once()

    assert extractor.extract.call_args.kwargs["comment"] == new_reason


def test_recommend_without_cleared_reason(
    client: TestClient,
    recommendation_dependencies,
) -> None:
    extractor, extractor_factory = recommendation_dependencies

    _, issued = make_session()
    headers = make_headers(issued.token)

    item = create_saved_interest(
        client,
        headers,
        "楽器の掛け合いが好き",
    )

    updated = client.patch(
        f"/interest-items/{item['id']}",
        headers=headers,
        json={"comment": None},
    )

    assert updated.status_code == 200
    assert updated.json()["comment"] is None

    result = recommend_from_saved_interest(
        client,
        headers,
        item["id"],
    )

    assert result["analysis"]["basis"] == "general_characteristics"
    assert result["analysis"]["features"] == []

    extractor_factory.assert_not_called()
    extractor.extract.assert_not_called()


def test_cannot_read_other_users_saved_interest(
    client: TestClient,
    recommendation_dependencies,
) -> None:
    _, extractor_factory = recommendation_dependencies

    _, owner_session = make_session()
    _, other_session = make_session()

    item = create_saved_interest(
        client,
        make_headers(owner_session.token),
        "本人だけの好きな理由",
    )

    response = client.get(
        f"/interest-items/{item['id']}",
        headers=make_headers(other_session.token),
    )

    assert response.status_code == 404

    extractor_factory.assert_not_called()
