from collections.abc import Generator
from uuid import uuid4

import pytest
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.base import Base
from app.models import InterestItem, Post, User


@pytest.fixture
def db() -> Generator[Session]:
    engine = create_engine("sqlite://")

    try:
        with engine.begin() as connection:
            connection.exec_driver_sql("PRAGMA foreign_keys=ON")
            Base.metadata.create_all(connection)

        with Session(engine) as session:
            yield session

    finally:
        engine.dispose()


def make_user(db: Session) -> User:
    user = User(display_name="Post Test User")

    db.add(user)
    db.flush()

    return user


def make_post(db: Session, user: User) -> Post:
    post = Post(
        author_user_id=user.id,
        hobby_label="ゲーム",
        content="ターン制RPGの戦略性が好きです。",
    )

    db.add(post)
    db.flush()

    return post


def test_create_post(db: Session) -> None:
    user = make_user(db)
    post = make_post(db, user)

    post_id = post.id

    db.expire_all()

    saved = db.get(Post, post_id)

    assert saved is not None
    assert saved.author_user_id == user.id
    assert saved.hobby_label == "ゲーム"
    assert saved.content == "ターン制RPGの戦略性が好きです。"
    assert saved.created_at is not None
    assert saved.updated_at is not None


def test_post_rejects_unknown_author(db: Session) -> None:
    post = Post(
        author_user_id=uuid4(),
        hobby_label="ゲーム",
        content="テスト投稿",
    )

    db.add(post)

    with pytest.raises(IntegrityError):
        db.flush()

    db.rollback()


def test_post_survives_interest_item_deletion(
    db: Session,
) -> None:
    user = make_user(db)

    interest = InterestItem(
        user_id=user.id,
        name="ゲーム",
        category="game",
        comment=None,
    )

    db.add(interest)
    db.flush()

    post = make_post(db, user)
    post_id = post.id

    db.delete(interest)
    db.flush()
    db.expire_all()

    saved = db.get(Post, post_id)

    assert saved is not None
    assert saved.hobby_label == "ゲーム"


def test_user_deletion_cascades_only_owned_posts(
    db: Session,
) -> None:
    owner = make_user(db)
    other_user = make_user(db)

    owned = make_post(db, owner)
    other = make_post(db, other_user)

    owned_id = owned.id
    other_id = other.id

    db.commit()

    db.delete(owner)
    db.commit()
    db.expunge_all()

    assert db.get(Post, owned_id) is None
    assert db.get(Post, other_id) is not None


@pytest.mark.parametrize(
    "field",
    ["author_user_id", "hobby_label", "content"],
)
def test_post_rejects_null_required_fields(
    db: Session,
    field: str,
) -> None:
    user = make_user(db)
    post = make_post(db, user)

    setattr(post, field, None)

    with pytest.raises(IntegrityError):
        db.flush()

    db.rollback()
