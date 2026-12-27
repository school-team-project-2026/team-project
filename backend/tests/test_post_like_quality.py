from datetime import timedelta
from uuid import UUID

import pytest
from conftest import TestingSessionLocal, test_engine
from fastapi.testclient import TestClient
from sqlalchemy import event, func, select, update
from sqlalchemy.orm import Session
from test_post_creation import NOW, make_headers, make_session
from test_post_read import create_test_post, read_headers

from app.models.post_like import PostLike
from app.models.user_session import UserSession
from app.routers import posts as posts_router
from app.services import session_service


@pytest.fixture(autouse=True)
def fixed_clock(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        session_service,
        "_utc_now",
        lambda: NOW,
    )


@pytest.mark.parametrize(
    "path",
    [
        "/posts",
        "/posts/feed",
    ],
)
def test_post_reads_do_not_issue_per_post_like_queries(
    client: TestClient,
    path: str,
) -> None:
    _, author_token = make_session()
    _, reader_token = make_session()

    posts = [
        create_test_post(
            client,
            author_token,
            content=f"投稿{i}",
        )
        for i in range(5)
    ]

    liked_ids = {
        posts[0]["id"],
        posts[2]["id"],
    }

    for post_id in liked_ids:
        response = client.put(
            f"/posts/{post_id}/like",
            headers=make_headers(reader_token),
        )

        assert response.status_code == 200

    statements: list[str] = []

    def capture_statement(
        conn,
        cursor,
        statement,
        parameters,
        context,
        executemany,
    ) -> None:
        statements.append(statement)

    event.listen(
        test_engine,
        "before_cursor_execute",
        capture_statement,
    )

    try:
        response = client.get(
            path,
            headers=read_headers(reader_token),
        )
    finally:
        event.remove(
            test_engine,
            "before_cursor_execute",
            capture_statement,
        )

    assert response.status_code == 200

    data = response.json()

    items = data["items"] if path == "/posts/feed" else data

    assert len(items) == 5

    for item in items:
        expected_liked = item["id"] in liked_ids

        assert item["is_liked"] is expected_liked
        assert item["like_count"] == int(expected_liked)

    like_queries = [
        statement
        for statement in statements
        if statement.lstrip().upper().startswith("SELECT")
        and "post_likes" in statement.lower()
    ]

    assert len(like_queries) == 1, like_queries


@pytest.mark.parametrize(
    ("method", "initially_liked"),
    [
        ("PUT", False),
        ("DELETE", True),
    ],
)
def test_like_mutation_rolls_back_on_response_failure(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    method: str,
    initially_liked: bool,
) -> None:
    user_id, token = make_session()

    post = create_test_post(
        client,
        token,
    )

    post_id = UUID(post["id"])
    path = f"/posts/{post_id}/like"

    if initially_liked:
        response = client.put(
            path,
            headers=make_headers(token),
        )

        assert response.status_code == 200

    def fail_response(*args, **kwargs):
        raise RuntimeError("Simulated response failure")

    monkeypatch.setattr(
        posts_router,
        "PostLikeRead",
        fail_response,
    )

    with pytest.raises(
        RuntimeError,
        match="Simulated response failure",
    ):
        client.request(
            method,
            path,
            headers=make_headers(token),
        )

    with TestingSessionLocal() as db:
        existing_like = db.get(
            PostLike,
            (post_id, user_id),
        )

        like_count = db.scalar(
            select(func.count())
            .select_from(PostLike)
            .where(PostLike.post_id == post_id)
        )

        assert (existing_like is not None) is initially_liked
        assert like_count == int(initially_liked)


def test_post_detail_reads_post_and_likes_in_one_query(
    client: TestClient,
) -> None:
    _, author_token = make_session()
    _, reader_token = make_session()

    post = create_test_post(
        client,
        author_token,
        content="ジャズが好きです。",
    )

    post_id = post["id"]

    response = client.put(
        f"/posts/{post_id}/like",
        headers=make_headers(reader_token),
    )

    assert response.status_code == 200

    statements: list[str] = []

    def capture_statement(
        conn,
        cursor,
        statement,
        parameters,
        context,
        executemany,
    ) -> None:
        statements.append(statement)

    event.listen(
        test_engine,
        "before_cursor_execute",
        capture_statement,
    )

    try:
        response = client.get(
            f"/posts/{post_id}",
            headers=read_headers(reader_token),
        )
    finally:
        event.remove(
            test_engine,
            "before_cursor_execute",
            capture_statement,
        )

    assert response.status_code == 200

    data = response.json()

    assert data["content"] == "ジャズが好きです。"
    assert data["like_count"] == 1
    assert data["is_liked"] is True

    normalized_statements = [
        " ".join(statement.lower().split()) for statement in statements
    ]

    post_queries = [
        statement
        for statement in normalized_statements
        if statement.startswith("select ") and "from posts " in statement
    ]

    assert len(post_queries) == 1, post_queries
    assert "post_likes" in post_queries[0]


@pytest.mark.parametrize(
    ("method", "initially_liked"),
    [
        ("PUT", False),
        ("DELETE", True),
    ],
)
def test_like_mutation_rolls_back_on_commit_failure(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    method: str,
    initially_liked: bool,
) -> None:
    user_id, token = make_session()

    post = create_test_post(
        client,
        token,
    )

    post_id = UUID(post["id"])
    path = f"/posts/{post_id}/like"

    if initially_liked:
        response = client.put(
            path,
            headers=make_headers(token),
        )

        assert response.status_code == 200

    # 認証時のlast_seen_at更新を確認できるようにする。
    with TestingSessionLocal.begin() as db:
        db.execute(
            update(UserSession)
            .where(UserSession.user_id == user_id)
            .values(
                last_seen_at=NOW - timedelta(minutes=5),
            ),
        )

    with TestingSessionLocal() as db:
        previous_seen = db.scalar(
            select(UserSession.last_seen_at).where(
                UserSession.user_id == user_id,
            ),
        )

    def fail_commit(db: Session) -> None:
        existing_like = db.get(
            PostLike,
            (post_id, user_id),
        )

        # Commit直前まで変更が反映されていることを確認。
        assert (existing_like is not None) is (method == "PUT")

        current_seen = db.scalar(
            select(UserSession.last_seen_at).where(
                UserSession.user_id == user_id,
            ),
        )

        assert current_seen != previous_seen

        raise RuntimeError("Simulated commit failure")

    monkeypatch.setattr(
        Session,
        "commit",
        fail_commit,
    )

    with pytest.raises(
        RuntimeError,
        match="Simulated commit failure",
    ):
        client.request(
            method,
            path,
            headers=make_headers(token),
        )

    with TestingSessionLocal() as db:
        existing_like = db.get(
            PostLike,
            (post_id, user_id),
        )

        current_seen = db.scalar(
            select(UserSession.last_seen_at).where(
                UserSession.user_id == user_id,
            ),
        )

        assert (existing_like is not None) is initially_liked
        assert current_seen == previous_seen
