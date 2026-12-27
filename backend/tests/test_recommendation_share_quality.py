from datetime import timedelta

import pytest
from conftest import TestingSessionLocal, test_engine
from fastapi.testclient import TestClient
from sqlalchemy import event, func, select, update
from sqlalchemy.orm import Session
from test_post_creation import NOW, make_headers, make_session
from test_post_read import read_headers
from test_recommendation_share_api import (
    PATH,
    count_posts,
    make_payload,
    seed_history,
)
from test_recommendation_share_integration import (
    EXPECTED_SHARED,
    create_shared_post,
)

from app.models.post import Post
from app.models.recommendation_history import RecommendationHistory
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
    "operation",
    [
        "create",
        "patch",
    ],
)
@pytest.mark.parametrize(
    ("field", "value"),
    [
        (
            "shared_recommendation",
            {
                "candidate_id": 999,
                "name": "偽装した候補",
                "domain": "ゲーム",
            },
        ),
        ("shared_candidate_id", 999),
        ("shared_candidate_name", "偽装した候補"),
        ("shared_candidate_domain", "ゲーム"),
    ],
)
def test_cannot_forge_shared_recommendation(
    client: TestClient,
    operation: str,
    field: str,
    value: object,
) -> None:
    if operation == "create":
        _, token = make_session()

        response = client.post(
            "/posts",
            json={
                "hobby_label": "音楽",
                "content": "偽装投稿",
                field: value,
            },
            headers=make_headers(token),
        )

        assert response.status_code == 422
        assert count_posts() == 0

    else:
        _, token, original = create_shared_post(client)

        path = f"/posts/{original['id']}"

        response = client.patch(
            path,
            json={
                "content": "不正な編集",
                field: value,
            },
            headers=make_headers(token),
        )

        assert response.status_code == 422

        detail = client.get(
            path,
            headers=read_headers(token),
        )

        assert detail.status_code == 200
        assert detail.json() == original
        assert count_posts() == 1

    assert response.headers["Cache-Control"] == "no-store"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("domain", "偽装した分野"),
        ("reason", "偽装した推薦理由"),
        ("analysis", {"summary": "偽装した分析結果"}),
        ("shared_candidate_name", "偽装した候補名"),
    ],
)
def test_share_api_rejects_forged_candidate_data(
    client: TestClient,
    field: str,
    value: object,
) -> None:
    user_id, token = make_session()
    history_id = seed_history(user_id)

    payload = make_payload(history_id)
    payload[field] = value

    response = client.post(
        PATH,
        json=payload,
        headers=make_headers(token),
    )

    assert response.status_code == 422
    assert response.headers["Cache-Control"] == "no-store"
    assert count_posts() == 0


@pytest.mark.parametrize(
    "path",
    [
        "/posts",
        "/posts/feed",
    ],
)
def test_public_reads_do_not_load_private_histories(
    client: TestClient,
    path: str,
) -> None:
    _, _, shared = create_shared_post(client)
    _, viewer_token = make_session()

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
            headers=read_headers(viewer_token),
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

    assert len(items) == 1

    assert items[0]["id"] == shared["id"]
    assert items[0]["shared_recommendation"] == EXPECTED_SHARED

    normalized_statements = [
        " ".join(statement.lower().split()) for statement in statements
    ]

    assert not any(
        "recommendation_histories" in statement for statement in normalized_statements
    )

    post_queries = [
        statement
        for statement in normalized_statements
        if statement.startswith("select ") and "from posts " in statement
    ]

    assert len(post_queries) == 1, post_queries

    assert "非公開の趣味" not in response.text
    assert "非公開の好きな理由" not in response.text
    assert "非公開の分析結果" not in response.text
    assert "非公開の推薦理由" not in response.text


@pytest.mark.parametrize(
    "failure",
    [
        "response",
        "commit",
    ],
)
def test_share_rolls_back_on_failure(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    failure: str,
) -> None:
    user_id, token = make_session()
    history_id = seed_history(user_id)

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

    def fail_response(
        post: Post,
        *args,
        **kwargs,
    ) -> None:
        assert post.id is not None
        assert post.shared_candidate_id == 1

        raise RuntimeError("Simulated response failure")

    def fail_commit(db: Session) -> None:
        pending_count = db.scalar(
            select(func.count())
            .select_from(Post)
            .where(Post.author_user_id == user_id),
        )

        assert pending_count == 1

        current_seen = db.scalar(
            select(UserSession.last_seen_at).where(
                UserSession.user_id == user_id,
            ),
        )

        assert current_seen != previous_seen

        raise RuntimeError("Simulated commit failure")

    if failure == "response":
        monkeypatch.setattr(
            posts_router,
            "build_post_read",
            fail_response,
        )
    else:
        monkeypatch.setattr(
            Session,
            "commit",
            fail_commit,
        )

    with pytest.raises(
        RuntimeError,
        match=f"Simulated {failure} failure",
    ):
        client.post(
            PATH,
            json=make_payload(history_id),
            headers=make_headers(token),
        )

    assert count_posts() == 0

    with TestingSessionLocal() as db:
        history = db.get(
            RecommendationHistory,
            history_id,
        )

        assert history is not None
        assert len(history.recommendations) == 1
        assert history.recommendations[0]["candidate_id"] == 1

        current_seen = db.scalar(
            select(UserSession.last_seen_at).where(
                UserSession.user_id == user_id,
            ),
        )

        assert current_seen == previous_seen
