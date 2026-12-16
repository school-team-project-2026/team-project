from uuid import UUID, uuid4

import pytest
from conftest import TestingSessionLocal
from fastapi.testclient import TestClient
from sqlalchemy.orm.attributes import flag_modified

from app.models.recommendation_history import RecommendationHistory
from app.models.user import User
from app.services.recommendation_sharing import (
    InvalidRecommendationSnapshotError,
    RecommendationShareNotFoundError,
    load_shared_recommendation,
)


def make_candidate() -> dict:
    return {
        "candidate_id": 1,
        "name": "ボルダリング",
        "domain": "スポーツ",
        "recommendation_type": "cross_genre",
        "reason": "非公開の推薦理由",
    }


@pytest.fixture
def share_history(
    client: TestClient,
) -> tuple[UUID, UUID, UUID]:
    with TestingSessionLocal.begin() as db:
        owner = User(display_name="Owner")
        other = User(display_name="Other")

        db.add_all([owner, other])
        db.flush()

        history = RecommendationHistory(
            user_id=owner.id,
            interest_text="非公開の趣味",
            liked_aspects="非公開の好きな理由",
            analysis={
                "summary": "非公開の分析結果",
                "features": ["非公開の特徴"],
                "basis": "user_comment",
            },
            recommendations=[make_candidate()],
            schema_version=1,
        )

        db.add(history)
        db.flush()

        return history.id, owner.id, other.id


def test_loads_only_public_candidate_fields(
    share_history: tuple[UUID, UUID, UUID],
) -> None:
    history_id, owner_id, _ = share_history

    with TestingSessionLocal() as db:
        result = load_shared_recommendation(
            db,
            history_id=history_id,
            user_id=owner_id,
            candidate_id=1,
        )

    assert result.model_dump() == {
        "candidate_id": 1,
        "name": "ボルダリング",
        "domain": "スポーツ",
    }


@pytest.mark.parametrize(
    "case",
    [
        "other_user",
        "missing_history",
        "missing_candidate",
    ],
)
def test_rejects_unavailable_recommendation(
    share_history: tuple[UUID, UUID, UUID],
    case: str,
) -> None:
    history_id, owner_id, other_id = share_history
    candidate_id = 1

    if case == "other_user":
        owner_id = other_id

    elif case == "missing_history":
        history_id = uuid4()

    elif case == "missing_candidate":
        candidate_id = 999

    with TestingSessionLocal() as db:
        with pytest.raises(
            RecommendationShareNotFoundError,
            match="Recommendation not found",
        ):
            load_shared_recommendation(
                db,
                history_id=history_id,
                user_id=owner_id,
                candidate_id=candidate_id,
            )


@pytest.mark.parametrize(
    ("version", "recommendations"),
    [
        (2, [make_candidate()]),
        (1, [make_candidate(), make_candidate()]),
        (1, [{"candidate_id": 1, "domain": "スポーツ"}]),
        (1, [{**make_candidate(), "name": ""}]),
        (1, [{**make_candidate(), "domain": "a" * 51}]),
        (1, [{**make_candidate(), "name": "不正\x00"}]),
        (1, [{**make_candidate(), "candidate_id": True}]),
        (1, [{**make_candidate(), "candidate_id": 1.0}]),
    ],
)
def test_rejects_invalid_snapshot(
    share_history: tuple[UUID, UUID, UUID],
    version: int,
    recommendations: list[dict],
) -> None:
    history_id, owner_id, _ = share_history

    with TestingSessionLocal.begin() as db:
        history = db.get(
            RecommendationHistory,
            history_id,
        )

        assert history is not None

        history.schema_version = version
        history.recommendations = recommendations

        flag_modified(
            history,
            "recommendations",
        )

    with TestingSessionLocal() as db:
        history = db.get(
            RecommendationHistory,
            history_id,
        )

        assert history is not None

        assert type(history.recommendations[0]["candidate_id"]) is type(
            recommendations[0]["candidate_id"]
        )

        with pytest.raises(
            InvalidRecommendationSnapshotError,
        ):
            load_shared_recommendation(
                db,
                history_id=history_id,
                user_id=owner_id,
                candidate_id=1,
            )
