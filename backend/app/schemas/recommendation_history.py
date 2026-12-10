from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import ConfigDict, field_validator

from app.schemas.recommendation import (
    RecommendationRequest,
    RecommendationResponse,
)


class RecommendationHistoryRequest(RecommendationRequest):
    model_config = ConfigDict(
        extra="forbid",
    )

    @field_validator(
        "interest_text",
        "liked_aspects",
        mode="before",
    )
    @classmethod
    def reject_nul_character(cls, value: object) -> object:
        if isinstance(value, str) and "\x00" in value:
            raise ValueError("NUL characters are not allowed.")

        return value


class RecommendationHistoryRead(RecommendationResponse):
    model_config = ConfigDict(
        from_attributes=True,
    )

    id: UUID
    interest_text: str
    liked_aspects: str | None
    schema_version: Literal[1]
    created_at: datetime
