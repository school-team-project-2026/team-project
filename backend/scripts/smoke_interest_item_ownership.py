from uuid import UUID, uuid4

from fastapi import HTTPException, Request
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.auth.dependencies import require_current_user_id
from app.core.auth_http import SESSION_COOKIE_NAME
from app.db.session import engine
from app.models import InterestItem, User
from app.routers.interest_items import (
    create_interest_item,
    delete_interest_item,
    get_interest_item,
    list_interest_items,
    update_interest_item,
)
from app.schemas.interest_item import (
    InterestItemCreate,
    InterestItemRead,
)
from app.services.session_service import create_session

EXPECTED_REVISION = "81cb6436ee18"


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


def verify_crud(
    factory: sessionmaker[Session],
    first_token: str,
    second_token: str,
    first_item: InterestItemRead,
    second_item: InterestItemRead,
) -> None:
    # 本人による詳細取得
    with factory() as db:
        user_id = require_current_user_id(
            make_request(first_token),
            db,
        )

        detail = get_interest_item(
            item_id=first_item.id,
            user_id=user_id,
            session=db,
        )

        assert detail == first_item

    print("[PASS] Item detail retrieval")

    # 他ユーザーによる詳細取得・更新・削除
    for method in ("GET", "PATCH", "DELETE"):
        with factory() as db:
            user_id = require_current_user_id(
                make_request(second_token),
                db,
            )

            try:
                if method == "GET":
                    get_interest_item(
                        item_id=first_item.id,
                        user_id=user_id,
                        session=db,
                    )

                elif method == "PATCH":
                    update_interest_item(
                        item_id=first_item.id,
                        payload={"name": "Unauthorized update"},
                        user_id=user_id,
                        session=db,
                    )

                else:
                    delete_interest_item(
                        item_id=first_item.id,
                        user_id=user_id,
                        session=db,
                    )

            except HTTPException as exc:
                assert exc.status_code == 404
                assert exc.detail == "Interest item not found."

            else:
                raise AssertionError(f"Unauthorized {method} succeeded.")

    # 不正操作後も元のデータが保持されていること
    with factory() as db:
        user_id = require_current_user_id(
            make_request(first_token),
            db,
        )

        detail = get_interest_item(
            item_id=first_item.id,
            user_id=user_id,
            session=db,
        )

        assert detail == first_item

    print("[PASS] Cross-owner CRUD rejection")

    # 本人による部分更新
    with factory() as db:
        user_id = require_current_user_id(
            make_request(first_token),
            db,
        )

        updated = update_interest_item(
            item_id=first_item.id,
            payload={
                "comment": "Updated smoke test comment",
            },
            user_id=user_id,
            session=db,
        )

        assert updated.model_dump() == {
            **first_item.model_dump(),
            "comment": "Updated smoke test comment",
        }

    # 別Sessionから更新結果を確認
    with factory() as db:
        user_id = require_current_user_id(
            make_request(first_token),
            db,
        )

        detail = get_interest_item(
            item_id=first_item.id,
            user_id=user_id,
            session=db,
        )

        assert detail == updated

    print("[PASS] Partial update")

    # 削除検証用の趣味を追加
    with factory() as db:
        user_id = require_current_user_id(
            make_request(first_token),
            db,
        )

        temporary_item = create_interest_item(
            payload=InterestItemCreate(
                name="Temporary Smoke Item",
                category="test",
                comment="Deletion test",
            ),
            user_id=user_id,
            session=db,
        )

    # 本人による削除
    with factory() as db:
        user_id = require_current_user_id(
            make_request(first_token),
            db,
        )

        response = delete_interest_item(
            item_id=temporary_item.id,
            user_id=user_id,
            session=db,
        )

        assert response.status_code == 204
        assert response.body == b""

    # 削除後に本人の一覧を確認
    with factory() as db:
        user_id = require_current_user_id(
            make_request(first_token),
            db,
        )

        items = list_interest_items(
            user_id=user_id,
            session=db,
        )

        assert items == [updated]

        assert (
            db.get(
                InterestItem,
                temporary_item.id,
            )
            is None
        )

    # 他ユーザーのデータに影響がないこと
    with factory() as db:
        user_id = require_current_user_id(
            make_request(second_token),
            db,
        )

        items = list_interest_items(
            user_id=user_id,
            session=db,
        )

        assert items == [second_item]

    print("[PASS] Owner-specific deletion")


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

            verify_crud(
                factory,
                first_session.token,
                second_session.token,
                first_item,
                second_item,
            )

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
