from datetime import UTC, datetime
from types import SimpleNamespace
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.schemas.recommendation_history import (
    RecommendationHistoryRead,
    RecommendationHistoryRequest,
)


@pytest.mark.parametrize(
    "reason",
    [None, "", "   "],
)
def test_history_request_without_reason(
    reason: str | None,
) -> None:
    request = RecommendationHistoryRequest(
        interest_text="ジャズ",
        liked_aspects=reason,
    )

    assert request.liked_aspects is None


def test_history_request_normalizes_input() -> None:
    request = RecommendationHistoryRequest(
        interest_text="  ジャズ  ",
        liked_aspects="  楽器の掛け合いが好き  ",
    )

    assert request.interest_text == "ジャズ"
    assert request.liked_aspects == "楽器の掛け合いが好き"


@pytest.mark.parametrize(
    "payload",
    [
        {"interest_text": ""},
        {"interest_text": " "},
        {"interest_text": "あ" * 201},
        {"interest_text": "ジャズ\x00"},
        {
            "interest_text": "ジャズ",
            "liked_aspects": "理由\x00",
        },
        {
            "interest_text": "ジャズ",
            "liked_aspects": "あ" * 1001,
        },
    ],
)
def test_history_request_rejects_invalid_input(
    payload: dict,
) -> None:
    with pytest.raises(ValidationError):
        RecommendationHistoryRequest.model_validate(payload)


@pytest.mark.parametrize(
    "field",
    [
        "id",
        "user_id",
        "analysis",
        "recommendations",
        "schema_version",
        "created_at",
    ],
)
def test_history_request_rejects_server_fields(
    field: str,
) -> None:
    with pytest.raises(ValidationError):
        RecommendationHistoryRequest.model_validate(
            {
                "interest_text": "ジャズ",
                field: None,
            }
        )


def test_history_read_from_attributes() -> None:
    history_id = uuid4()

    history = SimpleNamespace(
        id=history_id,
        interest_text="ジャズ",
        liked_aspects=None,
        schema_version=1,
        created_at=datetime(2026, 12, 9, tzinfo=UTC),
        analysis={
            "summary": "推薦候補を検索しました。",
            "features": [],
            "basis": "general_characteristics",
        },
        recommendations=[],
    )

    result = RecommendationHistoryRead.model_validate(history)

    assert result.id == history_id
    assert result.liked_aspects is None
    assert result.schema_version == 1
    assert result.analysis.basis == "general_characteristics"
    assert result.recommendations == []


def test_history_read_rejects_unsupported_version() -> None:
    with pytest.raises(ValidationError):
        RecommendationHistoryRead(
            id=uuid4(),
            interest_text="ジャズ",
            liked_aspects=None,
            schema_version=999,
            created_at=datetime(2026, 12, 9, tzinfo=UTC),
            analysis={
                "summary": "テスト",
                "features": [],
                "basis": "general_characteristics",
            },
            recommendations=[],
        )
