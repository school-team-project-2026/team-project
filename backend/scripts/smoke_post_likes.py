import argparse
from collections.abc import Generator
from concurrent.futures import ThreadPoolExecutor
from queue import Queue
from threading import Event
from unittest.mock import patch
from uuid import UUID, uuid4

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, delete, event, select, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.db.session import database_url, get_db
from app.main import app
from app.models.post import Post
from app.models.post_like import PostLike
from app.models.user import User
from app.routers import posts as posts_router
from app.services.session_service import create_session
from scripts.smoke_post_foundation import (
    create_test_post,
    make_headers,
    wait_for_blocking,
)

EXPECTED_REVISION = "92265442e34b"


def run_overlap(
    client: TestClient,
    engine: Engine,
    factory: sessionmaker,
    request_pids: Queue[int],
    post_id: UUID,
    first: tuple[str, str],
    second: tuple[str, str],
):
    first_locked = Event()
    release_first = Event()

    while not request_pids.empty():
        request_pids.get_nowait()

    def pause_after_lock(
        conn,
        cursor,
        statement,
        parameters,
        context,
        executemany,
    ) -> None:
        sql = " ".join(statement.lower().split())

        is_post_lock = "from posts " in sql and "for update" in sql

        is_post_delete = sql.startswith(
            "delete from posts ",
        )

        if not (is_post_lock or is_post_delete):
            return

        if first_locked.is_set():
            return

        first_locked.set()

        if not release_first.wait(timeout=15):
            raise TimeoutError(
                "First operation was not released.",
            )

    def send(operation: tuple[str, str]):
        method, token = operation
        path = f"/posts/{post_id}"

        if method == "DELETE_POST":
            method = "DELETE"
        else:
            path += "/like"

        return client.request(
            method,
            path,
            headers=make_headers(token),
        )

    event.listen(
        engine,
        "after_cursor_execute",
        pause_after_lock,
    )

    try:
        with ThreadPoolExecutor(max_workers=2) as executor:
            future_first = executor.submit(send, first)

            try:
                first_pid = request_pids.get(timeout=5)

                assert first_locked.wait(timeout=5)

                future_second = executor.submit(
                    send,
                    second,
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

            response_first = future_first.result(
                timeout=15,
            )

            response_second = future_second.result(
                timeout=15,
            )

    finally:
        event.remove(
            engine,
            "after_cursor_execute",
            pause_after_lock,
        )

    return response_first, response_second


def assert_result(
    response,
    post_id: UUID,
    expected: tuple[int, bool] | int,
) -> None:
    if isinstance(expected, int):
        assert response.status_code == expected

        if expected == 204:
            assert response.content == b""

        return

    expected_count, expected_liked = expected

    assert response.status_code == 200

    assert response.json() == {
        "post_id": str(post_id),
        "like_count": expected_count,
        "is_liked": expected_liked,
    }


def verify_detail_snapshot(
    client: TestClient,
    owner_token: str,
    token_a: str,
    token_b: str,
) -> None:
    post = create_test_post(
        client,
        owner_token,
        content="編集前の本文",
    )

    post_id = UUID(post["id"])
    path = f"/posts/{post_id}"

    entered = Event()
    release = Event()

    original_loader = posts_router.load_post_read

    def pause_before_load(*args, **kwargs):
        if not entered.is_set():
            entered.set()

            if not release.wait(timeout=15):
                raise TimeoutError(
                    "Detail read was not released.",
                )

        return original_loader(*args, **kwargs)

    def read_detail():
        return client.get(
            path,
            headers=make_headers(token_a),
        )

    with patch.object(
        posts_router,
        "load_post_read",
        side_effect=pause_before_load,
    ):
        with ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(read_detail)

            try:
                assert entered.wait(timeout=5)

                edited = client.patch(
                    path,
                    json={"content": "編集後の本文"},
                    headers=make_headers(owner_token),
                )

                assert edited.status_code == 200

                liked = client.put(
                    f"{path}/like",
                    headers=make_headers(token_b),
                )

                assert liked.status_code == 200

            finally:
                release.set()

            response = future.result(timeout=15)

    assert response.status_code == 200

    data = response.json()

    assert data["content"] == "編集後の本文"
    assert data["like_count"] == 1
    assert data["is_liked"] is True

    print("[PASS] 7. Consistent post detail snapshot")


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
                            display_name="Like Smoke Owner",
                        ),
                        User(
                            id=viewer_id,
                            display_name="Like Smoke Viewer",
                        ),
                    ],
                )

                db.flush()

                owner_session = create_session(
                    db,
                    owner_id,
                )

                viewer_session_a = create_session(
                    db,
                    viewer_id,
                )

                viewer_session_b = create_session(
                    db,
                    viewer_id,
                )

            owner_token = owner_session.token
            token_a = viewer_session_a.token
            token_b = viewer_session_b.token

            app.dependency_overrides[get_db] = override_get_db

            with TestClient(app) as client:

                def run_case(
                    name: str,
                    first: tuple[str, str],
                    second: tuple[str, str],
                    expected_first: tuple[int, bool] | int,
                    expected_second: tuple[int, bool] | int,
                    expected_users: set[UUID] | None,
                    initially_liked: bool = False,
                ) -> None:
                    post = create_test_post(
                        client,
                        owner_token,
                    )

                    post_id = UUID(post["id"])

                    if initially_liked:
                        response = client.put(
                            f"/posts/{post_id}/like",
                            headers=make_headers(token_a),
                        )

                        assert response.status_code == 200

                    response_first, response_second = run_overlap(
                        client,
                        engine,
                        factory,
                        request_pids,
                        post_id,
                        first,
                        second,
                    )

                    assert_result(
                        response_first,
                        post_id,
                        expected_first,
                    )

                    assert_result(
                        response_second,
                        post_id,
                        expected_second,
                    )

                    with factory() as db:
                        stored = db.get(Post, post_id)

                        liked_users = db.scalars(
                            select(PostLike.user_id).where(
                                PostLike.post_id == post_id,
                            ),
                        ).all()

                        if expected_users is None:
                            assert stored is None
                            assert liked_users == []
                        else:
                            assert stored is not None
                            assert set(liked_users) == expected_users
                            assert len(liked_users) == len(expected_users)

                    print(f"[PASS] {name}")

                run_case(
                    "1. Concurrent likes by the same user",
                    ("PUT", token_a),
                    ("PUT", token_b),
                    (1, True),
                    (1, True),
                    {viewer_id},
                )

                run_case(
                    "2. Concurrent likes by different users",
                    ("PUT", owner_token),
                    ("PUT", token_a),
                    (1, True),
                    (2, True),
                    {owner_id, viewer_id},
                )

                run_case(
                    "3. Like before unlike",
                    ("PUT", token_a),
                    ("DELETE", token_b),
                    (1, True),
                    (0, False),
                    set(),
                )

                run_case(
                    "4. Unlike before like",
                    ("DELETE", token_a),
                    ("PUT", token_b),
                    (0, False),
                    (1, True),
                    {viewer_id},
                    initially_liked=True,
                )

                run_case(
                    "5. Post deletion before like",
                    ("DELETE_POST", owner_token),
                    ("PUT", token_a),
                    204,
                    404,
                    None,
                    initially_liked=True,
                )

                run_case(
                    "6. Like before post deletion",
                    ("PUT", token_a),
                    ("DELETE_POST", owner_token),
                    (1, True),
                    204,
                    None,
                )

                verify_detail_snapshot(
                    client,
                    owner_token,
                    token_a,
                    token_b,
                )

        finally:
            app.dependency_overrides.pop(get_db, None)

            # 今回生成したテストユーザーだけを削除する。
            with factory.begin() as db:
                db.execute(
                    delete(User).where(
                        User.id.in_([owner_id, viewer_id]),
                    ),
                )

            print("[CLEANUP] Smoke test data removed.")

    finally:
        engine.dispose()

    print("[PASS] All post-like smoke tests completed.")


if __name__ == "__main__":
    main()
