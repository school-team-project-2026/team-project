from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.schemas.post import PostRecommendationShareCreate


def make_payload() -> dict:
    return {
        "history_id": str(uuid4()),
        "candidate_id": 1,
        "content": "興味を持った趣味です。",
    }


@pytest.mark.parametrize(
    "candidate_id",
    [
        1,
        2_147_483_647,
    ],
)
def test_valid_recommendation_share(
    candidate_id: int,
) -> None:
    payload = make_payload()
    payload["candidate_id"] = candidate_id
    payload["content"] = "  興味を持った趣味です。  "

    result = PostRecommendationShareCreate.model_validate(
        payload,
    )

    assert result.candidate_id == candidate_id
    assert result.content == "興味を持った趣味です。"


@pytest.mark.parametrize(
    "overrides",
    [
        {"candidate_id": 0},
        {"candidate_id": -1},
        {"candidate_id": 2_147_483_648},
        {"candidate_id": True},
        {"candidate_id": 1.0},
        {"candidate_id": "1"},
        {"candidate_id": None},
        {"history_id": "invalid"},
        {"history_id": None},
        {"content": ""},
        {"content": "   "},
        {"content": "a" * 501},
        {"content": "不正な文字\x00"},
        {"content": None},
        {"user_id": str(uuid4())},
        {"name": "偽装した候補名"},
    ],
)
def test_rejects_invalid_share_payload(
    overrides: dict,
) -> None:
    payload = make_payload()
    payload.update(overrides)

    with pytest.raises(ValidationError):
        PostRecommendationShareCreate.model_validate(
            payload,
        )


@pytest.mark.parametrize(
    "missing_field",
    [
        "history_id",
        "candidate_id",
        "content",
    ],
)
def test_rejects_missing_share_field(
    missing_field: str,
) -> None:
    payload = make_payload()
    del payload[missing_field]

    with pytest.raises(ValidationError):
        PostRecommendationShareCreate.model_validate(
            payload,
        )
