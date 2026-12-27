from uuid import UUID

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.recommendation_history import RecommendationHistory
from app.schemas.post import SharedRecommendationRead


class RecommendationShareNotFoundError(Exception):
    pass


class InvalidRecommendationSnapshotError(Exception):
    pass


def load_shared_recommendation(
    session: Session,
    *,
    history_id: UUID,
    user_id: UUID,
    candidate_id: int,
) -> SharedRecommendationRead:
    statement = (
        select(
            RecommendationHistory.schema_version,
            RecommendationHistory.recommendations,
        )
        .where(
            RecommendationHistory.id == history_id,
            RecommendationHistory.user_id == user_id,
        )
        .with_for_update()
    )

    row = session.execute(statement).one_or_none()

    if row is None:
        raise RecommendationShareNotFoundError(
            "Recommendation not found.",
        )

    schema_version, recommendations = row

    if (
        schema_version != 1
        or not isinstance(recommendations, list)
        or len(recommendations) > 5
    ):
        raise InvalidRecommendationSnapshotError(
            "Recommendation snapshot cannot be shared.",
        )

    for item in recommendations:
        if (
            not isinstance(item, dict)
            or type(item.get("candidate_id")) is not int
            or not 1 <= item["candidate_id"] <= 2_147_483_647
        ):
            raise InvalidRecommendationSnapshotError(
                "Recommendation snapshot cannot be shared.",
            )

    matches = [item for item in recommendations if item["candidate_id"] == candidate_id]

    if not matches:
        raise RecommendationShareNotFoundError(
            "Recommendation not found.",
        )

    if len(matches) != 1:
        raise InvalidRecommendationSnapshotError(
            "Recommendation snapshot cannot be shared.",
        )

    candidate = matches[0]

    try:
        return SharedRecommendationRead(
            candidate_id=candidate["candidate_id"],
            name=candidate.get("name"),
            domain=candidate.get("domain"),
        )

    except ValidationError:
        raise InvalidRecommendationSnapshotError(
            "Recommendation snapshot cannot be shared.",
        ) from None
