from collections.abc import Generator
from uuid import UUID, uuid4

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.base import Base
from app.models import InterestItem, User


@pytest.fixture
def db() -> Generator[Session]:
    engine = create_engine("sqlite://")

    try:
        with engine.connect() as connection:
            connection.exec_driver_sql("PRAGMA foreign_keys=ON")

            assert connection.exec_driver_sql("PRAGMA foreign_keys").scalar_one() == 1

            Base.metadata.create_all(connection)
            connection.commit()

            with Session(bind=connection) as session:
                yield session

    finally:
        engine.dispose()


def make_user(
    db: Session,
    display_name: str = "Hobbix User",
) -> User:
    user = User(display_name=display_name)

    db.add(user)
    db.flush()

    return user


def make_interest_item(
    user_id: UUID,
    name: str = "ブルーアーカイブ",
) -> InterestItem:
    return InterestItem(
        user_id=user_id,
        name=name,
        category="game",
        comment="世界観が好き",
    )


def test_interest_item_requires_owner(
    db: Session,
) -> None:
    item = InterestItem(
        name="ブルーアーカイブ",
        category="game",
        comment="世界観が好き",
    )

    db.add(item)

    with pytest.raises(IntegrityError):
        db.flush()

    db.rollback()


def test_interest_item_rejects_unknown_owner(
    db: Session,
) -> None:
    item = make_interest_item(
        user_id=uuid4(),
    )

    db.add(item)

    with pytest.raises(IntegrityError):
        db.flush()

    db.rollback()


def test_user_can_own_multiple_interest_items(
    db: Session,
) -> None:
    user = make_user(db)
    user_id = user.id

    db.add_all(
        [
            make_interest_item(
                user_id,
                "ブルーアーカイブ",
            ),
            make_interest_item(
                user_id,
                "モンスターストライク",
            ),
            make_interest_item(
                user_id,
                "ドラゴンクエスト",
            ),
        ]
    )

    db.commit()

    items = db.scalars(
        select(InterestItem).where(InterestItem.user_id == user_id)
    ).all()

    assert len(items) == 3

    assert {item.name for item in items} == {
        "ブルーアーカイブ",
        "モンスターストライク",
        "ドラゴンクエスト",
    }


def test_user_deletion_cascades_only_owned_items(
    db: Session,
) -> None:
    first_user = make_user(db, "User A")
    second_user = make_user(db, "User B")

    first_user_id = first_user.id
    second_user_id = second_user.id

    db.add_all(
        [
            make_interest_item(
                first_user_id,
                "ブルーアーカイブ",
            ),
            make_interest_item(
                first_user_id,
                "モンスターストライク",
            ),
            make_interest_item(
                second_user_id,
                "ドラゴンクエスト",
            ),
        ]
    )

    db.commit()

    db.delete(first_user)
    db.commit()

    remaining_items = db.scalars(select(InterestItem)).all()

    assert len(remaining_items) == 1
    assert remaining_items[0].user_id == second_user_id
    assert remaining_items[0].name == "ドラゴンクエスト"

    assert db.get(User, first_user_id) is None
    assert db.get(User, second_user_id) is not None


def test_user_deactivation_preserves_interest_items(
    db: Session,
) -> None:
    user = make_user(db)
    user_id = user.id

    db.add(make_interest_item(user_id))

    db.commit()

    user.is_active = False

    db.commit()

    items = db.scalars(
        select(InterestItem).where(InterestItem.user_id == user_id)
    ).all()

    assert len(items) == 1
    assert items[0].user_id == user_id

    stored_user = db.get(User, user_id)

    assert stored_user is not None
    assert stored_user.is_active is False
