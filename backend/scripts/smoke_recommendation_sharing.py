import argparse
from collections.abc import Generator
from concurrent.futures import ThreadPoolExecutor
from queue import Queue
from threading import Event
from uuid import UUID, uuid4

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, delete, event, func, select, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.db.session import database_url, get_db
from app.main import app
from app.models.post import Post
from app.models.post_like import PostLike
from app.models.recommendation_history import RecommendationHistory
from app.models.user import User
from app.services.session_service import create_session
from scripts.smoke_post_foundation import (
    make_headers,
    wait_for_blocking,
)

EXPECTED_REVISION = "804f7547d186"

EXPECTED_SHARED = {
    "candidate_id": 1,
    "name": "ボルダリング",
    "domain": "スポーツ",
}


def seed_history(
    factory: sessionmaker,
    user_id: UUID,
) -> UUID:
    with factory.begin() as db:
        history = RecommendationHistory(
            user_id=user_id,
            interest_text="非公開の趣味",
            liked_aspects="非公開の理由",
            analysis={
                "summary": "非公開の分析",
                "features": ["非公開の特徴"],
                "basis": "user_comment",
            },
            recommendations=[
                {
                    **EXPECTED_SHARED,
                    "recommendation_type": "cross_genre",
                    "reason": "非公開の推薦理由",
                },
            ],
            schema_version=1,
        )

        db.add(history)
        db.flush()

        return history.id


def run_overlap(
    client: TestClient,
    engine: Engine,
    factory: sessionmaker,
    request_pids: Queue[int],
    *,
    history_id: UUID,
    token_a: str,
    token_b: str,
    content: str,
    share_first: bool,
):
    first_locked = Event()
    release_first = Event()

    while not request_pids.empty():
        request_pids.get_nowait()

    def pause_first_operation(
        conn,
        cursor,
        statement,
        parameters,
        context,
        executemany,
    ) -> None:
        sql = " ".join(statement.lower().split())

        is_history_lock = (
            "from recommendation_histories " in sql and "for update" in sql
        )

        is_history_delete = sql.startswith(
            "delete from recommendation_histories ",
        )

        if not (is_history_lock or is_history_delete):
            return

        if first_locked.is_set():
            return

        first_locked.set()

        if not release_first.wait(timeout=15):
            raise TimeoutError(
                "First operation was not released.",
            )

    def share(token: str):
        return client.post(
            "/posts/recommendation-shares",
            json={
                "history_id": str(history_id),
                "candidate_id": 1,
                "content": content,
            },
            headers=make_headers(token),
        )

    def delete_history(token: str):
        return client.delete(
            f"/recommendation-history/{history_id}",
            headers=make_headers(token),
        )

    first = share if share_first else delete_history
    second = delete_history if share_first else share

    event.listen(
        engine,
        "after_cursor_execute",
        pause_first_operation,
    )

    try:
        with ThreadPoolExecutor(max_workers=2) as executor:
            first_future = executor.submit(
                first,
                token_a,
            )

            try:
                first_pid = request_pids.get(timeout=5)

                assert first_locked.wait(timeout=5)

                second_future = executor.submit(
                    second,
                    token_b,
                )

                second_pid = request_pids.get(timeout=5)

                assert first_pid != second_pid

                wait_for_blocking(
                    factory,
                    first_pid,
                    second_pid,
                )

            finally:
                release_first.set()

            response_first = first_future.result(
                timeout=15,
            )

            response_second = second_future.result(
                timeout=15,
            )

    finally:
        event.remove(
            engine,
            "after_cursor_execute",
            pause_first_operation,
        )

    return response_first, response_second


def verify_check_constraint(
    factory: sessionmaker,
    owner_id: UUID,
) -> None:
    with factory() as db:
        try:
            with db.begin_nested():
                db.add(
                    Post(
                        author_user_id=owner_id,
                        hobby_label="テスト",
                        content="不完全な共有情報",
                        shared_candidate_id=1,
                    ),
                )

                db.flush()

        except IntegrityError as exc:
            assert (
                exc.orig.diag.constraint_name == "ck_posts_shared_recommendation_fields"
            )

        else:
            raise AssertionError(
                "Invalid shared recommendation was accepted.",
            )

        finally:
            db.rollback()

    print("[PASS] 4. Shared recommendation CHECK constraint")


def main() -> None:
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--confirm-development-db",
        action="store_true",
        help="Confirm that the configured database is for development.",
    )

    args = parser.parse_args()

    if not args.confirm_development_db:
        parser.error(
            "--confirm-development-db is required.",
        )

    if database_url.get_backend_name() != "postgresql":
        parser.error("PostgreSQL is required.")

    engine = create_engine(
        database_url,
        hide_parameters=True,
        pool_pre_ping=True,
        connect_args={
            "connect_timeout": 5,
            "options": ("-c statement_timeout=12000 -c lock_timeout=8000"),
        },
    )

    factory = sessionmaker(
        bind=engine,
        expire_on_commit=False,
    )

    owner_id = uuid4()
    viewer_id = uuid4()
    request_pids: Queue[int] = Queue()

    def override_get_db() -> Generator[Session]:
        with factory() as db:
            pid = db.scalar(
                text("SELECT pg_backend_pid()"),
            )

            assert pid is not None

            request_pids.put(pid)

            yield db

    try:
        with factory() as db:
            revisions = db.scalars(
                text("SELECT version_num FROM alembic_version"),
            ).all()

            assert revisions == [EXPECTED_REVISION]

        print(
            f"Database: {database_url.host}/{database_url.database}",
        )

        print(f"Revision: {EXPECTED_REVISION}")

        try:
            with factory.begin() as db:
                db.add_all(
                    [
                        User(
                            id=owner_id,
                            display_name="Share Smoke Owner",
                        ),
                        User(
                            id=viewer_id,
                            display_name="Share Smoke Viewer",
                        ),
                    ],
                )

                db.flush()

                session_a = create_session(
                    db,
                    owner_id,
                )

                session_b = create_session(
                    db,
                    owner_id,
                )

                viewer_session = create_session(
                    db,
                    viewer_id,
                )

            token_a = session_a.token
            token_b = session_b.token
            viewer_token = viewer_session.token

            app.dependency_overrides[get_db] = override_get_db

            with TestClient(app) as client:
                # CASE 1: 共有が先行
                history_id = seed_history(
                    factory,
                    owner_id,
                )

                shared, deleted = run_overlap(
                    client,
                    engine,
                    factory,
                    request_pids,
                    history_id=history_id,
                    token_a=token_a,
                    token_b=token_b,
                    content="共有先行テスト",
                    share_first=True,
                )

                assert shared.status_code == 201
                assert deleted.status_code == 204

                shared_data = shared.json()
                post_id = UUID(shared_data["id"])

                assert shared_data["shared_recommendation"] == EXPECTED_SHARED

                with factory() as db:
                    assert (
                        db.get(
                            RecommendationHistory,
                            history_id,
                        )
                        is None
                    )

                    stored = db.get(Post, post_id)

                    assert stored is not None
                    assert stored.author_user_id == owner_id
                    assert stored.shared_candidate_id == 1
                    assert stored.shared_candidate_name == "ボルダリング"
                    assert stored.shared_candidate_domain == "スポーツ"

                print("[PASS] 1. Share before history deletion")

                # CASE 2: 履歴削除が先行
                history_id = seed_history(
                    factory,
                    owner_id,
                )

                deleted, shared = run_overlap(
                    client,
                    engine,
                    factory,
                    request_pids,
                    history_id=history_id,
                    token_a=token_a,
                    token_b=token_b,
                    content="削除先行テスト",
                    share_first=False,
                )

                assert deleted.status_code == 204
                assert shared.status_code == 404

                assert shared.json() == {
                    "detail": "Recommendation not found.",
                }

                with factory() as db:
                    assert (
                        db.get(
                            RecommendationHistory,
                            history_id,
                        )
                        is None
                    )

                    count = db.scalar(
                        select(func.count())
                        .select_from(Post)
                        .where(
                            Post.author_user_id == owner_id,
                            Post.content == "削除先行テスト",
                        ),
                    )

                    assert count == 0

                print("[PASS] 2. History deletion before share")

                # CASE 3: 既存SNS機能との連携
                path = f"/posts/{post_id}"

                response = client.get(
                    path,
                    headers=make_headers(viewer_token),
                )

                assert response.status_code == 200
                assert response.json()["is_mine"] is False
                assert response.json()["shared_recommendation"] == EXPECTED_SHARED

                response = client.put(
                    f"{path}/like",
                    headers=make_headers(viewer_token),
                )

                assert response.status_code == 200
                assert response.json()["like_count"] == 1
                assert response.json()["is_liked"] is True

                response = client.delete(
                    path,
                    headers=make_headers(token_a),
                )

                assert response.status_code == 204

                with factory() as db:
                    assert db.get(Post, post_id) is None

                    remaining_likes = db.scalar(
                        select(func.count())
                        .select_from(PostLike)
                        .where(
                            PostLike.post_id == post_id,
                        ),
                    )

                    assert remaining_likes == 0

                print(
                    "[PASS] 3. Shared post read, like and delete cascade",
                )

                # CASE 4: PostgreSQL上のCHECK制約
                verify_check_constraint(
                    factory,
                    owner_id,
                )

        finally:
            app.dependency_overrides.pop(
                get_db,
                None,
            )

            with factory.begin() as db:
                db.execute(
                    delete(User).where(
                        User.id.in_(
                            [owner_id, viewer_id],
                        ),
                    ),
                )

            print("[CLEANUP] Smoke test data removed.")

    finally:
        engine.dispose()

    print("[PASS] All recommendation sharing smoke tests completed.")


if __name__ == "__main__":
    main()
