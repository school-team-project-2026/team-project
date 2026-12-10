import pytest
from pydantic import TypeAdapter, ValidationError

from app.schemas.interest_item import (
    InterestItemCreate,
    InterestItemUpdate,
)

BASE_PAYLOAD = {
    "name": "ターン制RPG",
    "category": "game",
}


def test_create_without_comment() -> None:
    item = InterestItemCreate(**BASE_PAYLOAD)

    assert item.comment is None


def test_create_with_null_comment() -> None:
    item = InterestItemCreate(
        **BASE_PAYLOAD,
        comment=None,
    )

    assert item.comment is None


def test_create_with_comment() -> None:
    item = InterestItemCreate(
        **BASE_PAYLOAD,
        comment="  戦略を考えることが好き  ",
    )

    assert item.comment == "戦略を考えることが好き"


@pytest.mark.parametrize("length", [1, 999, 1000])
def test_create_accepts_comment_length(length: int) -> None:
    item = InterestItemCreate(
        **BASE_PAYLOAD,
        comment="あ" * length,
    )

    assert len(item.comment) == length


@pytest.mark.parametrize(
    "comment",
    ["", "   ", "あ" * 1001, "理由\x00"],
)
def test_create_rejects_invalid_comment(comment: str) -> None:
    with pytest.raises(ValidationError):
        InterestItemCreate(
            **BASE_PAYLOAD,
            comment=comment,
        )


def test_update_omitted_comment() -> None:
    adapter = TypeAdapter(InterestItemUpdate)

    result = adapter.validate_python(
        {"name": "音楽鑑賞"},
    )

    assert "comment" not in result


def test_update_null_comment() -> None:
    adapter = TypeAdapter(InterestItemUpdate)

    result = adapter.validate_python(
        {"comment": None},
    )

    assert result == {"comment": None}


@pytest.mark.parametrize("length", [1, 999, 1000])
def test_update_accepts_comment_length(length: int) -> None:
    adapter = TypeAdapter(InterestItemUpdate)

    result = adapter.validate_python(
        {"comment": "あ" * length},
    )

    assert len(result["comment"]) == length


@pytest.mark.parametrize(
    "comment",
    ["", "   ", "あ" * 1001, "理由\x00"],
)
def test_update_rejects_invalid_comment(comment: str) -> None:
    adapter = TypeAdapter(InterestItemUpdate)

    with pytest.raises(ValidationError):
        adapter.validate_python(
            {"comment": comment},
        )
