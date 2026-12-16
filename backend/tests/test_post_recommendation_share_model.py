from collections.abc import Generator
from uuid import UUID

import pytest
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import app.models  # noqa: F401
from app.db.base import Base
from app.models.post import Post
from app.models.user import User


@pytest.fixture
def db() -> Generator[Session]:
    engine = create_engine("sqlite://")

    try:
        with engine.begin() as connection:
            connection.exec_driver_sql(
                "PRAGMA foreign_keys=ON",
            )
            Base.metadata.create_all(connection)

        with Session(engine) as session:
            yield session

    finally:
        engine.dispose()


@pytest.fixture
def author_id(db: Session) -> UUID:
    user = User(
        display_name="Share Model Test User",
    )

    db.add(user)
    db.flush()

    return user.id


def test_normal_post_without_shared_recommendation(
    db: Session,
    author_id: UUID,
) -> None:
    post = Post(
        author_user_id=author_id,
        hobby_label="音楽",
        content="通常の投稿です。",
    )

    db.add(post)
    db.flush()

    assert post.shared_candidate_id is None
    assert post.shared_candidate_name is None
    assert post.shared_candidate_domain is None


def test_post_with_shared_recommendation(
    db: Session,
    author_id: UUID,
) -> None:
    post = Post(
        author_user_id=author_id,
        hobby_label="スポーツ",
        content="興味を持った趣味です。",
        shared_candidate_id=123,
        shared_candidate_name="ボルダリング",
        shared_candidate_domain="スポーツ",
    )

    db.add(post)
    db.flush()

    post_id = post.id

    db.commit()

    stored = db.get(Post, post_id)

    assert stored is not None
    assert stored.shared_candidate_id == 123
    assert stored.shared_candidate_name == "ボルダリング"
    assert stored.shared_candidate_domain == "スポーツ"


def test_shared_recommendation_accepts_length_boundaries(
    db: Session,
    author_id: UUID,
) -> None:
    post = Post(
        author_user_id=author_id,
        hobby_label="a" * 50,
        content="境界値テスト",
        shared_candidate_id=1,
        shared_candidate_name="a" * 200,
        shared_candidate_domain="a" * 50,
    )

    db.add(post)
    db.flush()

    assert len(post.shared_candidate_name) == 200
    assert len(post.shared_candidate_domain) == 50


@pytest.mark.parametrize(
    "overrides",
    [
        {"shared_candidate_id": None},
        {"shared_candidate_name": None},
        {"shared_candidate_domain": None},
        {
            "shared_candidate_id": None,
            "shared_candidate_name": None,
        },
        {
            "shared_candidate_id": None,
            "shared_candidate_domain": None,
        },
        {
            "shared_candidate_name": None,
            "shared_candidate_domain": None,
        },
        {"shared_candidate_id": 0},
        {"shared_candidate_id": -1},
        {"shared_candidate_name": ""},
        {"shared_candidate_domain": ""},
        {"shared_candidate_name": "a" * 201},
        {"shared_candidate_domain": "a" * 51},
    ],
)
def test_rejects_invalid_shared_recommendation(
    db: Session,
    author_id: UUID,
    overrides: dict,
) -> None:
    values = {
        "shared_candidate_id": 1,
        "shared_candidate_name": "ボルダリング",
        "shared_candidate_domain": "スポーツ",
    }

    values.update(overrides)

    post = Post(
        author_user_id=author_id,
        hobby_label="スポーツ",
        content="不正な共有データのテスト",
        **values,
    )

    db.add(post)

    with pytest.raises(IntegrityError):
        db.flush()

    db.rollback()
