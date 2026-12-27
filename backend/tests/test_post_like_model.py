from collections.abc import Iterator
from uuid import UUID, uuid4

import pytest
from sqlalchemy import create_engine, func, insert, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.base import Base
from app.models import Post, PostLike, User


@pytest.fixture
def db() -> Iterator[Session]:
    engine = create_engine("sqlite://")

    try:
        with engine.connect() as connection:
            connection.exec_driver_sql(
                "PRAGMA foreign_keys = ON",
            )
            Base.metadata.create_all(connection)
            connection.commit()

            with Session(
                bind=connection,
                expire_on_commit=False,
            ) as session:
                yield session
    finally:
        engine.dispose()


def create_user(
    db: Session,
    display_name: str,
) -> User:
    user = User(display_name=display_name)

    db.add(user)
    db.flush()

    return user


def create_post(
    db: Session,
    author_user_id: UUID,
) -> Post:
    post = Post(
        author_user_id=author_user_id,
        hobby_label="ゲーム",
        content="テスト投稿",
    )

    db.add(post)
    db.flush()

    return post


def count_likes(db: Session) -> int:
    return (
        db.scalar(
            select(func.count()).select_from(PostLike),
        )
        or 0
    )


def test_post_like_composite_primary_key(
    db: Session,
) -> None:
    user_a = create_user(db, "ユーザーA")
    user_b = create_user(db, "ユーザーB")

    post_a = create_post(db, user_a.id)
    post_b = create_post(db, user_a.id)

    db.add_all(
        [
            PostLike(
                post_id=post_a.id,
                user_id=user_a.id,
            ),
            PostLike(
                post_id=post_a.id,
                user_id=user_b.id,
            ),
            PostLike(
                post_id=post_b.id,
                user_id=user_a.id,
            ),
        ],
    )

    db.commit()

    assert count_likes(db) == 3

    like = db.get(
        PostLike,
        (post_a.id, user_a.id),
    )

    assert like is not None
    assert like.created_at is not None


def test_post_like_rejects_duplicate(
    db: Session,
) -> None:
    user = create_user(db, "ユーザーA")
    post = create_post(db, user.id)

    db.add(
        PostLike(
            post_id=post.id,
            user_id=user.id,
        ),
    )

    db.commit()

    with pytest.raises(IntegrityError):
        db.execute(
            insert(PostLike).values(
                post_id=post.id,
                user_id=user.id,
            ),
        )

    db.rollback()

    assert count_likes(db) == 1


@pytest.mark.parametrize(
    "invalid_field",
    [
        "post_id",
        "user_id",
    ],
)
def test_post_like_rejects_missing_reference(
    db: Session,
    invalid_field: str,
) -> None:
    user = create_user(db, "ユーザーA")
    post = create_post(db, user.id)

    db.commit()

    values = {
        "post_id": post.id,
        "user_id": user.id,
    }

    values[invalid_field] = uuid4()

    with pytest.raises(IntegrityError):
        db.execute(
            insert(PostLike).values(**values),
        )

    db.rollback()

    assert count_likes(db) == 0


def test_post_like_cascades_on_post_delete(
    db: Session,
) -> None:
    author = create_user(db, "投稿者")
    reader = create_user(db, "閲覧者")

    post_a = create_post(db, author.id)
    post_b = create_post(db, author.id)

    db.add_all(
        [
            PostLike(
                post_id=post_a.id,
                user_id=reader.id,
            ),
            PostLike(
                post_id=post_a.id,
                user_id=author.id,
            ),
            PostLike(
                post_id=post_b.id,
                user_id=reader.id,
            ),
        ],
    )

    db.commit()

    db.delete(post_a)
    db.commit()

    likes = db.scalars(
        select(PostLike),
    ).all()

    assert len(likes) == 1
    assert likes[0].post_id == post_b.id


def test_post_like_cascades_on_user_delete(
    db: Session,
) -> None:
    author = create_user(db, "投稿者")
    reader = create_user(db, "閲覧者")

    post = create_post(db, author.id)

    db.add_all(
        [
            PostLike(
                post_id=post.id,
                user_id=reader.id,
            ),
            PostLike(
                post_id=post.id,
                user_id=author.id,
            ),
        ],
    )

    db.commit()

    db.delete(reader)
    db.commit()

    likes = db.scalars(
        select(PostLike),
    ).all()

    assert len(likes) == 1
    assert likes[0].user_id == author.id
    assert likes[0].post_id == post.id

    assert db.get(Post, post.id) is not None
