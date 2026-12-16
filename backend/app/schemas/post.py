from datetime import datetime
from typing import Annotated, TypedDict
from uuid import UUID

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    with_config,
)

HobbyLabel = Annotated[
    str,
    StringConstraints(
        strict=True,
        strip_whitespace=True,
        min_length=1,
        max_length=50,
        pattern=r"^[^\x00]*$",
    ),
]

PostContent = Annotated[
    str,
    StringConstraints(
        strict=True,
        strip_whitespace=True,
        min_length=1,
        max_length=500,
        pattern=r"^[^\x00]*$",
    ),
]


class PostCreate(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )

    hobby_label: HobbyLabel
    content: PostContent


@with_config(ConfigDict(extra="forbid"))
class PostUpdateFields(TypedDict, total=False):
    hobby_label: HobbyLabel
    content: PostContent


def validate_non_empty_update(
    value: PostUpdateFields,
) -> PostUpdateFields:
    if not value:
        raise ValueError("At least one field must be provided.")

    return value


PostUpdate = Annotated[
    PostUpdateFields,
    AfterValidator(validate_non_empty_update),
    Field(json_schema_extra={"minProperties": 1}),
]


class PostRead(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )

    id: UUID
    hobby_label: str
    content: str
    created_at: datetime
    updated_at: datetime
    is_mine: bool
    like_count: int = Field(ge=0)
    is_liked: bool


class PostFeedRead(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )

    items: list[PostRead]
    next_cursor: str | None


class PostLikeRead(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )

    post_id: UUID
    like_count: int = Field(ge=0)
    is_liked: bool
