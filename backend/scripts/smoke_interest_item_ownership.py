from uuid import UUID, uuid4

from fastapi import Request
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.auth.dependencies import require_current_user_id
from app.core.auth_http import SESSION_COOKIE_NAME
from app.db.session import engine
from app.models import InterestItem, User
from app.routers.interest_items import (
    create_interest_item,
    list_interest_items,
)
from app.schemas.interest_item import InterestItemCreate
from app.services.session_service import create_session

EXPECTED_REVISION = "aa818b1bf5a5"


def make_request(token: str) -> Request:
    return Request(
        {
            "type": "http",
            "headers": [
                (
                    b"cookie",
                    (f"{SESSION_COOKIE_NAME}={token}").encode("ascii"),
                ),
            ],
        }
    )


def expect_integrity_error(
    factory: sessionmaker[Session],
    owner_id: UUID | None,
    expected_sqlstate: str,
) -> None:
    with factory() as db:
        item = InterestItem(
            user_id=owner_id,
            name="Smoke Test",
            category="test",
            comment="Integrity constraint test",
        )

        db.add(item)

        try:
            db.flush()

        except IntegrityError as exc:
            sqlstate = getattr(
                exc.orig,
                "sqlstate",
                None,
            )

            assert sqlstate == expected_sqlstate

            db.rollback()

        else:
            raise AssertionError("Expected an IntegrityError")


def main() -> None:
    if engine.dialect.name != "postgresql":
        raise RuntimeError("PostgreSQL is required.")

    with engine.connect() as connection:
        transaction = connection.begin()

        try:
            connection.execute(text("SET LOCAL lock_timeout = '5s'"))

            connection.execute(text("SET LOCAL statement_timeout = '15s'"))

            revision = connection.execute(
                text("SELECT version_num FROM alembic_version")
            ).scalar_one()

            assert revision == EXPECTED_REVISION

            print("[PASS] Migration revision")

            factory = sessionmaker(
                bind=connection,
                expire_on_commit=False,
                join_transaction_mode="create_savepoint",
            )

            # テスト用ユーザーとSessionを作成
            with factory.begin() as db:
                first_user = User(display_name="Ownership Smoke User A")

                second_user = User(display_name="Ownership Smoke User B")

                db.add_all([first_user, second_user])

                db.flush()

                first_user_id = first_user.id
                second_user_id = second_user.id

                first_session = create_session(
                    db,
                    first_user_id,
                )

                second_session = create_session(
                    db,
                    second_user_id,
                )

            print("[PASS] Users and sessions created")

            # User Aの趣味登録
            with factory() as db:
                authenticated_id = require_current_user_id(
                    make_request(first_session.token),
                    db,
                )

                assert authenticated_id == first_user_id

                first_item = create_interest_item(
                    payload=InterestItemCreate(
                        name="ブルーアーカイブ",
                        category="game",
                        comment="Smoke Test A",
                    ),
                    user_id=authenticated_id,
                    session=db,
                )

            # User Bの趣味登録
            with factory() as db:
                authenticated_id = require_current_user_id(
                    make_request(second_session.token),
                    db,
                )

                assert authenticated_id == second_user_id

                second_item = create_interest_item(
                    payload=InterestItemCreate(
                        name="映画鑑賞",
                        category="movie",
                        comment="Smoke Test B",
                    ),
                    user_id=authenticated_id,
                    session=db,
                )

            print("[PASS] Authenticated item creation")

            # User Aの一覧取得
            with factory() as db:
                authenticated_id = require_current_user_id(
                    make_request(first_session.token),
                    db,
                )

                items = list_interest_items(
                    user_id=authenticated_id,
                    session=db,
                )

                assert [item.id for item in items] == [first_item.id]

            # User Bの一覧取得
            with factory() as db:
                authenticated_id = require_current_user_id(
                    make_request(second_session.token),
                    db,
                )

                items = list_interest_items(
                    user_id=authenticated_id,
                    session=db,
                )

                assert [item.id for item in items] == [second_item.id]

            print("[PASS] Owner isolation")

            # NOT NULL制約
            expect_integrity_error(
                factory,
                owner_id=None,
                expected_sqlstate="23502",
            )

            print("[PASS] NOT NULL constraint")

            # FK制約
            expect_integrity_error(
                factory,
                owner_id=uuid4(),
                expected_sqlstate="23503",
            )

            print("[PASS] Foreign key constraint")

            # CASCADE削除
            with factory.begin() as db:
                user = db.get(
                    User,
                    first_user_id,
                )

                assert user is not None

                db.delete(user)

            with factory() as db:
                assert (
                    db.get(
                        InterestItem,
                        first_item.id,
                    )
                    is None
                )

                remaining = db.get(
                    InterestItem,
                    second_item.id,
                )

                assert remaining is not None
                assert remaining.user_id == second_user_id

            print("[PASS] Owner-specific CASCADE")

        finally:
            transaction.rollback()

    # 外側のRollback後に、別Connectionから確認
    with engine.connect() as connection:
        remaining_users = connection.execute(
            select(User.id).where(User.id.in_([first_user_id, second_user_id]))
        ).all()

        remaining_items = connection.execute(
            select(InterestItem.id).where(
                InterestItem.id.in_([first_item.id, second_item.id])
            )
        ).all()

        assert remaining_users == []
        assert remaining_items == []

    print("[PASS] Test data rollback")
    print("\nAll ownership smoke tests passed.")


if __name__ == "__main__":
    main()
