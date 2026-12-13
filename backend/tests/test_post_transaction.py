from datetime import timedelta
from uuid import UUID

import pytest
from conftest import TestingSessionLocal
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session
from test_post_creation import NOW, make_headers, make_session
from test_post_read import create_test_post
from test_post_security import call_post_api, snapshot_posts

from app.models.user_session import UserSession
from app.routers import posts
from app.services import session_service


@pytest.fixture(autouse=True)
def fixed_clock(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        session_service,
        "_utc_now",
        lambda: NOW,
    )


def prepare_last_seen_at(user_id: UUID):
    with TestingSessionLocal.begin() as db:
        user_session = db.scalars(
            select(UserSession).where(
                UserSession.user_id == user_id,
            ),
        ).one()

        user_session.last_seen_at = NOW - timedelta(minutes=1)

    return read_last_seen_at(user_id)


def read_last_seen_at(user_id: UUID):
    with TestingSessionLocal() as db:
        return db.scalar(
            select(UserSession.last_seen_at).where(
                UserSession.user_id == user_id,
            ),
        )


@pytest.mark.parametrize(
    "operation",
    ["create", "update", "delete"],
)
def test_post_mutation_rolls_back_on_commit_failure(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    operation: str,
) -> None:
    user_id, token = make_session()

    post = create_test_post(client, token)

    before = snapshot_posts()
    previous_last_seen = prepare_last_seen_at(user_id)

    def failing_commit(self: Session) -> None:
        raise RuntimeError("Simulated commit failure")

    with monkeypatch.context() as patch:
        patch.setattr(
            Session,
            "commit",
            failing_commit,
        )

        with pytest.raises(
            RuntimeError,
            match="Simulated commit failure",
        ):
            call_post_api(
                client,
                operation,
                post["id"],
                make_headers(token),
            )

    assert snapshot_posts() == before

    assert read_last_seen_at(user_id) == previous_last_seen


@pytest.mark.parametrize(
    "operation",
    ["create", "update"],
)
def test_post_mutation_rolls_back_on_response_failure(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    operation: str,
) -> None:
    user_id, token = make_session()

    post = create_test_post(client, token)

    before = snapshot_posts()
    previous_last_seen = prepare_last_seen_at(user_id)

    def failing_build_post_read(*args, **kwargs):
        raise ValueError("Simulated response failure")

    with monkeypatch.context() as patch:
        patch.setattr(
            posts,
            "build_post_read",
            failing_build_post_read,
        )

        with pytest.raises(
            ValueError,
            match="Simulated response failure",
        ):
            call_post_api(
                client,
                operation,
                post["id"],
                make_headers(token),
            )

    assert snapshot_posts() == before

    assert read_last_seen_at(user_id) == previous_last_seen
