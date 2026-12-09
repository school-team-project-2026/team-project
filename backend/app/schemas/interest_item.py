from datetime import datetime
from typing import Annotated, TypedDict

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    with_config,
)

# PostgreSQLに保存できないNUL文字を拒否する。
NonNulString = Annotated[
    str,
    Field(pattern=r"^[^\x00]*$"),
]


class InterestItemBase(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
    )

    name: NonNulString = Field(
        min_length=1,
        max_length=200,
    )

    category: NonNulString = Field(
        min_length=1,
        max_length=50,
    )

    comment: NonNulString = Field(
        min_length=1,
    )


class InterestItemCreate(InterestItemBase):
    pass


class InterestItemRead(InterestItemBase):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        from_attributes=True,
    )

    id: int
    created_at: datetime


@with_config(
    ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
        json_schema_extra={"minProperties": 1},
    )
)
class InterestItemUpdateFields(
    TypedDict,
    total=False,
):
    name: Annotated[
        NonNulString,
        Field(min_length=1, max_length=200),
    ]

    category: Annotated[
        NonNulString,
        Field(min_length=1, max_length=50),
    ]

    comment: Annotated[
        NonNulString,
        Field(min_length=1),
    ]


def require_update_fields(
    value: InterestItemUpdateFields,
) -> InterestItemUpdateFields:
    if not value:
        raise ValueError("At least one field is required.")

    return value


InterestItemUpdate = Annotated[
    InterestItemUpdateFields,
    AfterValidator(require_update_fields),
]
