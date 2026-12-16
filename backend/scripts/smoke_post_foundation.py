import argparse
from collections.abc import Generator
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from queue import Queue
from threading import Event
from time import monotonic, sleep
from unittest.mock import patch
from uuid import UUID, uuid4

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, delete, select, text, update
from sqlalchemy.orm import Session, sessionmaker

from app.core.auth_http import SESSION_COOKIE_NAME
from app.core.config import settings
from app.db.session import database_url, get_db
from app.main import app
from app.models.post import Post
from app.models.user import User
from app.routers import posts as posts_router
from app.services.session_service import create_session

EXPECTED_REVISION = "804f7547d186"

PUBLIC_FIELDS = {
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


def make_headers(token: str) -> dict[str, str]:
    return {
        "Cookie": f"{SESSION_COOKIE_NAME}={token}",
        "Origin": settings.frontend_origin,
        "X-Hobbix-CSRF": "1",
    }


def create_test_post(
    client: TestClient,
    token: str,
    content: str = "PostgreSQL Smoke Test",
) -> dict:
    response = client.post(
        "/posts",
        json={
            "hobby_label": "テスト",
            "content": content,
        },
        headers=make_headers(token),
    )

    assert response.status_code == 201

    return response.json()


def wait_for_blocking(
    factory: sessionmaker,
    leader_pid: int,
    follower_pid: int,
) -> None:
    deadline = monotonic() + 5

    with factory() as observer:
        while monotonic() < deadline:
            blocked = observer.scalar(
                text(
                    """
                    SELECT :leader = ANY(
                        pg_blocking_pids(:follower)
                    )
                    """
                ),
                {
                    "leader": leader_pid,
                    "follower": follower_pid,
                },
            )

            if blocked:
                return

            sleep(0.05)

    raise RuntimeError("Expected PostgreSQL lock wait was not observed.")


def verify_concurrency(
    client: TestClient,
    factory: sessionmaker,
    request_pids: Queue[int],
    owner_id: UUID,
    token: str,
    delete_first: bool,
) -> None:
    post = create_test_post(client, token)
    post_id = UUID(post["id"])
    path = f"/posts/{post_id}"

    # 以前のHTTPリクエストで取得したPIDを除去する。
    while not request_pids.empty():
        request_pids.get_nowait()

    def follower_request():
        if delete_first:
            return client.patch(
                path,
                json={"content": "競合中の更新"},
                headers=make_headers(token),
            )

        return client.delete(
            path,
            headers=make_headers(token),
        )

    with ThreadPoolExecutor(max_workers=1) as executor:
        with factory() as leader:
            try:
                leader_pid = leader.scalar(
                    text("SELECT pg_backend_pid()"),
                )

                if delete_first:
                    statement = delete(Post).where(
                        Post.id == post_id,
                        Post.author_user_id == owner_id,
                    )
                else:
                    statement = (
                        update(Post)
                        .where(
                            Post.id == post_id,
                            Post.author_user_id == owner_id,
                        )
                        .values(content="先行する更新")
                    )

                result = leader.execute(statement)

                assert result.rowcount == 1

                future = executor.submit(follower_request)

                follower_pid = request_pids.get(timeout=3)

                assert leader_pid != follower_pid

                wait_for_blocking(
                    factory,
                    leader_pid,
                    follower_pid,
                )

                leader.commit()

            finally:
                leader.rollback()

        response = future.result(timeout=15)

    expected_status = 404 if delete_first else 204

    assert response.status_code == expected_status

    if not delete_first:
        assert response.content == b""

    with factory() as db:
        assert db.get(Post, post_id) is None


def verify_parallel_updates(
    client: TestClient,
    factory: sessionmaker,
    owner_id: UUID,
    token_a: str,
) -> None:
    # 同一ユーザーに別のセッションを発行する。
    with factory.begin() as db:
        issued = create_session(db, owner_id)

    token_b = issued.token

    original = create_test_post(
        client,
        token_a,
        content="元の投稿",
    )

    post_id = UUID(original["id"])
    path = f"/posts/{post_id}"

    first_entered = Event()
    release_first = Event()

    original_update = posts_router.update

    def pause_first_update(*args, **kwargs):
        if not first_entered.is_set():
            # Aは認証済みで、トランザクション開始済み。
            # 投稿のUPDATE直前に処理を停止する。
            first_entered.set()

            if not release_first.wait(timeout=10):
                raise TimeoutError(
                    "First update was not released.",
                )

        return original_update(*args, **kwargs)

    def first_request():
        return client.patch(
            path,
            json={"content": "セッションAによる編集"},
            headers=make_headers(token_a),
        )

    with patch.object(
        posts_router,
        "update",
        side_effect=pause_first_update,
    ):
        with ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(first_request)

            try:
                assert first_entered.wait(timeout=3)

                # Aが先に認証した状態で、Bの編集を完了させる。
                response_b = client.patch(
                    path,
                    json={"hobby_label": "セッションB"},
                    headers=make_headers(token_b),
                )

                assert response_b.status_code == 200

            finally:
                release_first.set()

            response_a = future.result(timeout=15)

    assert response_a.status_code == 200

    data_a = response_a.json()
    data_b = response_b.json()

    updated_at_a = datetime.fromisoformat(
        data_a["updated_at"],
    )

    updated_at_b = datetime.fromisoformat(
        data_b["updated_at"],
    )

    # 後から確定したAの更新日時がBより古くないこと。
    assert updated_at_a >= updated_at_b

    # Bの変更内容も失われていないこと。
    assert data_a["hobby_label"] == "セッションB"
    assert data_a["content"] == "セッションAによる編集"

    assert data_a["created_at"] == original["created_at"]

    with factory() as db:
        post = db.get(Post, post_id)

        assert post is not None
        assert post.updated_at == updated_at_a
        assert post.hobby_label == "セッションB"
        assert post.content == "セッションAによる編集"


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

    engine = create_engine(
        database_url,
        hide_parameters=True,
        pool_pre_ping=True,
        connect_args={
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
        # Migrationが期待どおり適用されていることを確認する。
        with factory() as db:
            revisions = db.scalars(
                text("SELECT version_num FROM alembic_version"),
            ).all()

            assert revisions == [EXPECTED_REVISION]

        print(f"Database: {database_url.host}/{database_url.database}")

        print(f"Revision: {EXPECTED_REVISION}")

        try:
            with factory.begin() as db:
                owner = User(
                    id=owner_id,
                    display_name="Post Smoke Owner",
                )

                viewer = User(
                    id=viewer_id,
                    display_name="Post Smoke Viewer",
                )

                db.add_all([owner, viewer])
                db.flush()

                owner_session = create_session(
                    db,
                    owner_id,
                )

                viewer_session = create_session(
                    db,
                    viewer_id,
                )

            owner_token = owner_session.token
            viewer_token = viewer_session.token

            app.dependency_overrides[get_db] = override_get_db

            with TestClient(app) as client:
                # CASE 1: 投稿作成・実DBへの保存
                post = create_test_post(
                    client,
                    owner_token,
                    content="元の投稿",
                )

                post_id = UUID(post["id"])
                path = f"/posts/{post_id}"

                assert set(post) == PUBLIC_FIELDS
                assert post["is_mine"] is True

                with factory() as db:
                    stored = db.get(Post, post_id)

                    assert stored is not None
                    assert stored.author_user_id == owner_id
                    assert stored.content == "元の投稿"
                    assert stored.created_at.utcoffset() is not None
                    assert stored.updated_at.utcoffset() is not None

                print("[PASS] 1. Create and persistence")

                # CASE 2: 他ユーザーによる閲覧
                response = client.get(
                    path,
                    headers=make_headers(viewer_token),
                )

                assert response.status_code == 200
                assert set(response.json()) == PUBLIC_FIELDS
                assert response.json()["is_mine"] is False

                listing = client.get(
                    "/posts",
                    params={"limit": 100},
                    headers=make_headers(viewer_token),
                )

                assert listing.status_code == 200
                assert isinstance(listing.json(), list)

                for item in listing.json():
                    assert set(item) == PUBLIC_FIELDS

                print("[PASS] 2. Cross-user read and privacy")

                # CASE 3: 他ユーザーからの変更禁止
                response = client.patch(
                    path,
                    json={"content": "不正な編集"},
                    headers=make_headers(viewer_token),
                )

                assert response.status_code == 404

                response = client.delete(
                    path,
                    headers=make_headers(viewer_token),
                )

                assert response.status_code == 404

                with factory() as db:
                    stored = db.get(Post, post_id)

                    assert stored is not None
                    assert stored.content == "元の投稿"

                print("[PASS] 3. Ownership enforcement")

                # CASE 4: 編集と更新日時の検証
                previous_updated_at = datetime(
                    2026,
                    1,
                    1,
                    tzinfo=UTC,
                )

                with factory.begin() as db:
                    stored = db.get(Post, post_id)

                    assert stored is not None

                    stored.updated_at = previous_updated_at

                response = client.patch(
                    path,
                    json={"content": "編集後の投稿"},
                    headers=make_headers(owner_token),
                )

                assert response.status_code == 200

                updated = response.json()

                assert updated["content"] == "編集後の投稿"
                assert updated["hobby_label"] == post["hobby_label"]
                assert updated["created_at"] == post["created_at"]
                assert updated["is_mine"] is True

                with factory() as db:
                    stored = db.get(Post, post_id)

                    assert stored is not None
                    assert stored.updated_at > previous_updated_at
                    assert stored.content == "編集後の投稿"

                print("[PASS] 4. Partial update and timestamps")

                # CASE 5: 削除と再取得
                response = client.delete(
                    path,
                    headers=make_headers(owner_token),
                )

                assert response.status_code == 204
                assert response.content == b""

                with factory() as db:
                    assert db.get(Post, post_id) is None

                response = client.get(
                    path,
                    headers=make_headers(viewer_token),
                )

                assert response.status_code == 404

                print("[PASS] 5. Delete and subsequent read")

                # CASE 6: 削除が先行する競合
                verify_concurrency(
                    client,
                    factory,
                    request_pids,
                    owner_id,
                    owner_token,
                    delete_first=True,
                )

                print("[PASS] 6. Delete before update")

                # CASE 7: 編集が先行する競合
                verify_concurrency(
                    client,
                    factory,
                    request_pids,
                    owner_id,
                    owner_token,
                    delete_first=False,
                )

                print("[PASS] 7. Update before delete")

                # CASE 8: 同一ユーザーの異なるセッションによる並行編集
                verify_parallel_updates(
                    client,
                    factory,
                    owner_id,
                    owner_token,
                )

                print("[PASS] 8. Parallel updates and timestamp monotonicity")

                # CASE 9: ユーザー削除時のCASCADE
                owner_post = create_test_post(
                    client,
                    owner_token,
                )

                viewer_post = create_test_post(
                    client,
                    viewer_token,
                )

                with factory.begin() as db:
                    db.execute(
                        delete(User).where(
                            User.id == owner_id,
                        ),
                    )

                with factory() as db:
                    assert (
                        db.get(
                            Post,
                            UUID(owner_post["id"]),
                        )
                        is None
                    )

                    assert (
                        db.get(
                            Post,
                            UUID(viewer_post["id"]),
                        )
                        is not None
                    )

                    remaining = db.scalars(
                        select(Post).where(
                            Post.author_user_id == owner_id,
                        ),
                    ).all()

                    assert remaining == []

                print("[PASS] 9. User deletion cascade")

        finally:
            app.dependency_overrides.pop(get_db, None)

            # 今回作成したテストユーザーだけを削除する。
            # 投稿・セッションはFKのCASCADEで削除される。
            with factory.begin() as db:
                db.execute(
                    delete(User).where(
                        User.id.in_([owner_id, viewer_id]),
                    ),
                )

            print("[CLEANUP] Smoke test data removed.")

    finally:
        engine.dispose()

    print("[CLEANUP] All PostgreSQL smoke test cases completed.")


if __name__ == "__main__":
    main()
