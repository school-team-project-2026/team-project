from datetime import timedelta
from unittest.mock import Mock

import pytest
from conftest import TestingSessionLocal
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from test_interest_item_security import (
    NOW,
    make_headers,
    make_session,
)

from app.models import RecommendationHistory, User, UserSession
from app.schemas.recommendation import RecommendationResponse
from app.services import session_service


@pytest.fixture
def fake_generation(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(
        session_service,
        "_utc_now",
        lambda: NOW,
    )

    extractor = Mock(return_value=None)

    monkeypatch.setattr(
        "app.routers.recommendation_history.get_extractor",
        extractor,
    )

    generator = Mock()

    monkeypatch.setattr(
        "app.routers.recommendation_history.generate_recommendations",
        generator,
    )

    return generator, extractor


def make_result(
    *,
    with_reason: bool,
    empty: bool = False,
) -> RecommendationResponse:
    recommendations = []

    if not empty:
        recommendations.append(
            {
                "candidate_id": 16,
                "name": "ジャズ鑑賞",
                "domain": "音楽",
                "recommendation_type": "same_genre",
                "reason": "即興演奏が特徴です。",
            }
        )

    return RecommendationResponse(
        analysis={
            "summary": "推薦候補を検索しました。",
            "features": ["楽器の掛け合い"] if with_reason else [],
            "basis": ("user_comment" if with_reason else "general_characteristics"),
        },
        recommendations=recommendations,
    )


def count_histories() -> int:
    with TestingSessionLocal() as db:
        return db.scalar(select(func.count()).select_from(RecommendationHistory)) or 0


@pytest.mark.parametrize(
    ("reason", "empty"),
    [
        ("楽器の掛け合いが好き", False),
        (None, False),
        (None, True),
    ],
)
def test_create_recommendation_history(
    client: TestClient,
    fake_generation,
    reason: str | None,
    empty: bool,
) -> None:
    generator, _ = fake_generation

    user_id, issued = make_session()

    def generate(**kwargs):
        assert not kwargs["session"].in_transaction()

        return make_result(
            with_reason=reason is not None,
            empty=empty,
        )

    generator.side_effect = generate

    response = client.post(
        "/recommendation-history",
        headers=make_headers(issued.token),
        json={
            "interest_text": "ジャズ",
            "liked_aspects": reason,
        },
    )

    assert response.status_code == 201

    body = response.json()

    assert body["interest_text"] == "ジャズ"
    assert body["liked_aspects"] == reason
    assert body["schema_version"] == 1
    assert len(body["recommendations"]) == (0 if empty else 1)
    assert "user_id" not in body

    assert count_histories() == 1

    with TestingSessionLocal() as db:
        history = db.scalar(select(RecommendationHistory))

        assert history is not None
        assert history.user_id == user_id
        assert history.interest_text == "ジャズ"
        assert history.liked_aspects == reason
        assert history.analysis == body["analysis"]
        assert history.recommendations == body["recommendations"]


def test_history_requires_authentication(
    client: TestClient,
    fake_generation,
) -> None:
    generator, extractor = fake_generation

    response = client.post(
        "/recommendation-history",
        headers=make_headers(),
        json={"interest_text": "ジャズ"},
    )

    assert response.status_code == 401
    assert count_histories() == 0

    generator.assert_not_called()
    extractor.assert_not_called()


def test_history_requires_csrf(
    client: TestClient,
    fake_generation,
) -> None:
    generator, extractor = fake_generation

    _, issued = make_session()

    response = client.post(
        "/recommendation-history",
        headers={
            "Cookie": f"hobbix_session={issued.token}",
        },
        json={"interest_text": "ジャズ"},
    )

    assert response.status_code == 403
    assert count_histories() == 0

    generator.assert_not_called()
    extractor.assert_not_called()


def test_failed_recommendation_is_not_saved(
    client: TestClient,
    fake_generation,
) -> None:
    generator, _ = fake_generation

    _, issued = make_session()

    generator.side_effect = HTTPException(
        status_code=503,
        detail="推薦サービスを利用できません。",
    )

    response = client.post(
        "/recommendation-history",
        headers=make_headers(issued.token),
        json={"interest_text": "ジャズ"},
    )

    assert response.status_code == 503
    assert count_histories() == 0


def test_session_revoked_during_recommendation(
    client: TestClient,
    fake_generation,
) -> None:
    generator, _ = fake_generation

    _, issued = make_session()

    def generate(**kwargs):
        assert not kwargs["session"].in_transaction()

        # 推薦処理中に別のDB Sessionからログアウトする。
        with TestingSessionLocal() as db:
            assert session_service.revoke_session(
                db,
                issued.token,
            )
            db.commit()

        return make_result(with_reason=False)

    generator.side_effect = generate

    response = client.post(
        "/recommendation-history",
        headers=make_headers(issued.token),
        json={"interest_text": "ジャズ"},
    )

    assert response.status_code == 401
    assert count_histories() == 0


def test_session_idle_timeout_during_recommendation(
    client: TestClient,
    fake_generation,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    generator, _ = fake_generation

    _, issued = make_session()

    idle_deadline = NOW + session_service.SESSION_IDLE_TIMEOUT

    # 絶対期限には到達していないことを保証する。
    assert idle_deadline < issued.expires_at

    def generate(**kwargs):
        assert not kwargs["session"].in_transaction()

        monkeypatch.setattr(
            session_service,
            "_utc_now",
            lambda: idle_deadline,
        )

        return make_result(with_reason=False)

    generator.side_effect = generate

    response = client.post(
        "/recommendation-history",
        headers=make_headers(issued.token),
        json={"interest_text": "ジャズ"},
    )

    assert response.status_code == 401
    assert count_histories() == 0

    generator.assert_called_once()


def test_session_absolute_expiry_during_recommendation(
    client: TestClient,
    fake_generation,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    generator, _ = fake_generation

    _, issued = make_session()

    remaining = timedelta(minutes=10)
    started_at = issued.expires_at - remaining

    # 推薦処理時間がアイドル期限未満であることを保証する。
    assert remaining < session_service.SESSION_IDLE_TIMEOUT

    # 絶対期限直前まで継続利用していた状態を再現する。
    with TestingSessionLocal() as db:
        session = db.get(
            UserSession,
            issued.session_id,
        )

        assert session is not None

        session.last_seen_at = started_at - timedelta(minutes=1)

        db.commit()

    monkeypatch.setattr(
        session_service,
        "_utc_now",
        lambda: started_at,
    )

    def generate(**kwargs):
        assert not kwargs["session"].in_transaction()

        # 推薦処理中に絶対期限へ到達する。
        monkeypatch.setattr(
            session_service,
            "_utc_now",
            lambda: issued.expires_at,
        )

        return make_result(with_reason=False)

    generator.side_effect = generate

    response = client.post(
        "/recommendation-history",
        headers=make_headers(issued.token),
        json={"interest_text": "ジャズ"},
    )

    assert response.status_code == 401
    assert count_histories() == 0

    generator.assert_called_once()


def test_user_disabled_during_recommendation(
    client: TestClient,
    fake_generation,
) -> None:
    generator, _ = fake_generation

    user_id, issued = make_session()

    def generate(**kwargs):
        assert not kwargs["session"].in_transaction()

        with TestingSessionLocal() as db:
            user = db.get(User, user_id)

            assert user is not None

            user.is_active = False

            db.commit()

        return make_result(with_reason=False)

    generator.side_effect = generate

    response = client.post(
        "/recommendation-history",
        headers=make_headers(issued.token),
        json={"interest_text": "ジャズ"},
    )

    assert response.status_code == 401
    assert count_histories() == 0


def test_history_commit_failure_rolls_back(
    client: TestClient,
    fake_generation,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    generator, _ = fake_generation

    _, issued = make_session()

    failing_commit = Mock(side_effect=RuntimeError("Simulated history commit failure"))

    def generate(**kwargs):
        db = kwargs["session"]

        assert not db.in_transaction()

        # 初回の認証Commit後に、
        # 履歴保存時のCommitだけを失敗させる。
        monkeypatch.setattr(
            db,
            "commit",
            failing_commit,
        )

        return make_result(with_reason=False)

    generator.side_effect = generate

    with pytest.raises(
        RuntimeError,
        match="Simulated history commit failure",
    ):
        client.post(
            "/recommendation-history",
            headers=make_headers(issued.token),
            json={"interest_text": "ジャズ"},
        )

    failing_commit.assert_called_once_with()

    assert count_histories() == 0


@pytest.mark.parametrize(
    "payload",
    [
        {"interest_text": ""},
        {"interest_text": "ジャズ\x00"},
        {
            "interest_text": "ジャズ",
            "liked_aspects": "あ" * 1001,
        },
        {
            "interest_text": "ジャズ",
            "user_id": "unauthorized-user",
        },
    ],
)
def test_invalid_history_input_does_not_generate(
    client: TestClient,
    fake_generation,
    payload: dict,
) -> None:
    generator, extractor = fake_generation

    _, issued = make_session()

    response = client.post(
        "/recommendation-history",
        headers=make_headers(issued.token),
        json=payload,
    )

    assert response.status_code == 422

    generator.assert_not_called()
    extractor.assert_not_called()

    assert count_histories() == 0
