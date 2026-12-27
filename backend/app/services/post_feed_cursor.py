import base64
import json
import re
from datetime import UTC, datetime
from typing import Literal
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict

from app.schemas.post import HobbyLabel

MAX_CURSOR_LENGTH = 1024


class PostFeedCursor(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        strict=True,
    )

    version: Literal[1]
    created_at: AwareDatetime
    post_id: UUID
    hobby_label: HobbyLabel | None


def _encode_payload(payload: bytes) -> str:
    return base64.urlsafe_b64encode(payload).decode("ascii").rstrip("=")


def encode_post_feed_cursor(
    *,
    created_at: datetime,
    post_id: UUID,
    hobby_label: str | None,
) -> str:
    # SQLiteのテストDBから取得した日時はUTCとして扱う。
    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=UTC)

    cursor = PostFeedCursor(
        version=1,
        created_at=created_at.astimezone(UTC),
        post_id=post_id,
        hobby_label=hobby_label,
    )

    return _encode_payload(
        cursor.model_dump_json().encode("utf-8"),
    )


def decode_post_feed_cursor(
    token: str,
    *,
    hobby_label: str | None,
) -> PostFeedCursor:
    if not token or len(token) > MAX_CURSOR_LENGTH:
        raise ValueError("Invalid cursor.")

    try:
        padding = "=" * (-len(token) % 4)

        payload = base64.b64decode(
            token + padding,
            altchars=b"-_",
            validate=True,
        )

        if _encode_payload(payload) != token:
            raise ValueError("Invalid cursor encoding.")

        data = json.loads(payload.decode("utf-8"))

        if not isinstance(data, dict):
            raise ValueError("Invalid cursor payload.")

        version = data.get("version")

        if not isinstance(version, int) or isinstance(version, bool) or version != 1:
            raise ValueError("Invalid cursor version.")

        created_at = data.get("created_at")

        if not isinstance(created_at, str):
            raise ValueError("Invalid cursor datetime.")

        if (
            re.fullmatch(
                r"[0-9]{4}-[0-9]{2}-[0-9]{2}"
                r"T[0-9]{2}:[0-9]{2}:[0-9]{2}"
                r"(?:\.[0-9]{1,6})?"
                r"(?:Z|[+-][0-9]{2}:[0-9]{2})",
                created_at,
            )
            is None
        ):
            raise ValueError("Invalid cursor datetime.")

        cursor = PostFeedCursor.model_validate_json(payload)
        normalized_datetime = cursor.created_at.astimezone(UTC)

    except (ValueError, OverflowError) as exc:
        raise ValueError("Invalid cursor.") from exc

    if cursor.hobby_label != hobby_label:
        raise ValueError("Cursor filter mismatch.")

    return cursor.model_copy(
        update={"created_at": normalized_datetime},
    )
