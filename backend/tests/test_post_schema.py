from datetime import UTC, datetime
from uuid import uuid4

import pytest
from pydantic import TypeAdapter, ValidationError

from app.schemas.post import PostCreate, PostRead, PostUpdate

post_update_adapter = TypeAdapter(PostUpdate)


def test_post_create_normalizes_whitespace() -> None:
    result = PostCreate(
        hobby_label="  音楽  ",
        content="  ジャズが好きです。  ",
    )

    assert result.hobby_label == "音楽"
    assert result.content == "ジャズが好きです。"


@pytest.mark.parametrize(
    ("field", "length"),
    [
        ("hobby_label", 1),
        ("hobby_label", 50),
        ("content", 1),
        ("content", 500),
    ],
)
def test_post_create_accepts_boundary(
    field: str,
    length: int,
) -> None:
    payload = {
        "hobby_label": "音楽",
        "content": "ジャズが好きです。",
    }
    payload[field] = "あ" * length

    result = PostCreate.model_validate(payload)

    assert len(getattr(result, field)) == length


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("hobby_label", ""),
        ("hobby_label", "   "),
        ("hobby_label", "あ" * 51),
        ("hobby_label", "音楽\x00"),
        ("hobby_label", None),
        ("hobby_label", 123),
        ("hobby_label", []),
        ("hobby_label", {}),
        ("content", ""),
        ("content", "   "),
        ("content", "あ" * 501),
        ("content", "投稿\x00本文"),
        ("content", None),
        ("content", 123),
        ("content", []),
        ("content", {}),
    ],
)
def test_post_create_rejects_invalid_value(
    field: str,
    value: object,
) -> None:
    payload: dict[str, object] = {
        "hobby_label": "音楽",
        "content": "ジャズが好きです。",
    }
    payload[field] = value

    with pytest.raises(ValidationError):
        PostCreate.model_validate(payload)


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"hobby_label": "音楽"},
        {"content": "ジャズが好きです。"},
    ],
)
def test_post_create_requires_both_fields(
    payload: dict[str, str],
) -> None:
    with pytest.raises(ValidationError):
        PostCreate.model_validate(payload)


@pytest.mark.parametrize(
    "field",
    [
        "id",
        "author_user_id",
        "user_id",
        "created_at",
        "updated_at",
        "is_mine",
        "likes",
    ],
)
def test_post_create_rejects_unknown_fields(
    field: str,
) -> None:
    payload = {
        "hobby_label": "音楽",
        "content": "ジャズが好きです。",
        field: "unexpected",
    }

    with pytest.raises(ValidationError):
        PostCreate.model_validate(payload)


@pytest.mark.parametrize(
    ("payload", "expected"),
    [
        (
            {"hobby_label": "  音楽  "},
            {"hobby_label": "音楽"},
        ),
        (
            {"content": "  更新した投稿  "},
            {"content": "更新した投稿"},
        ),
        (
            {
                "hobby_label": "読書",
                "content": "小説が好きです。",
            },
            {
                "hobby_label": "読書",
                "content": "小説が好きです。",
            },
        ),
    ],
)
def test_post_update_accepts_partial_update(
    payload: dict[str, str],
    expected: dict[str, str],
) -> None:
    result = post_update_adapter.validate_python(payload)

    assert result == expected


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"hobby_label": None},
        {"content": None},
        {"hobby_label": ""},
        {"content": ""},
        {"hobby_label": "   "},
        {"content": "   "},
        {"hobby_label": "あ" * 51},
        {"content": "あ" * 501},
        {"hobby_label": "音楽\x00"},
        {"content": "投稿\x00本文"},
        {"hobby_label": 123},
        {"content": 123},
        {"id": str(uuid4())},
        {"author_user_id": str(uuid4())},
        {"user_id": str(uuid4())},
        {"created_at": "2026-12-10T00:00:00Z"},
        {"updated_at": "2026-12-10T00:00:00Z"},
        {"is_mine": True},
        {"likes": 100},
    ],
)
def test_post_update_rejects_invalid_payload(
    payload: dict[str, object],
) -> None:
    with pytest.raises(ValidationError):
        post_update_adapter.validate_python(payload)


@pytest.mark.parametrize(
    "schema",
    [TypeAdapter(PostCreate), TypeAdapter(PostUpdate)],
)
def test_post_input_accepts_trimmed_maximum_length(
    schema: TypeAdapter,
) -> None:
    result = schema.validate_python(
        {
            "hobby_label": " " + "あ" * 50 + " ",
            "content": " " + "あ" * 500 + " ",
        },
    )

    if isinstance(result, PostCreate):
        result = result.model_dump()

    assert len(result["hobby_label"]) == 50
    assert len(result["content"]) == 500


def test_post_create_accepts_multiline_content() -> None:
    result = PostCreate(
        hobby_label="音楽",
        content="ジャズが好きです。\n最近はピアノも聴きます。",
    )

    assert "\n" in result.content


@pytest.mark.parametrize("is_mine", [True, False])
def test_post_read_exposes_only_allowed_fields(
    is_mine: bool,
) -> None:
    now = datetime(2026, 12, 10, tzinfo=UTC)

    result = PostRead(
        id=uuid4(),
        hobby_label="音楽",
        content="ジャズが好きです。",
        created_at=now,
        updated_at=now,
        is_mine=is_mine,
        like_count=3,
        is_liked=True,
        shared_recommendation=None,
    )

    data = result.model_dump(mode="json")

    assert set(data) == {
        "id",
        "hobby_label",
        "content",
        "created_at",
        "updated_at",
        "is_mine",
        "like_count",
        "is_liked",
        "shared_recommendation",
    }

    assert data["is_mine"] is is_mine
    assert result.like_count == 3
    assert result.is_liked is True


def test_post_read_rejects_author_information() -> None:
    now = datetime(2026, 12, 10, tzinfo=UTC)

    with pytest.raises(ValidationError):
        PostRead.model_validate(
            {
                "id": uuid4(),
                "hobby_label": "音楽",
                "content": "ジャズが好きです。",
                "created_at": now,
                "updated_at": now,
                "is_mine": False,
                "author_user_id": uuid4(),
            },
        )
