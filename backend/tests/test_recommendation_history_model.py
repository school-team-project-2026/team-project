from collections.abc import Generator
from uuid import uuid4

import pytest
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import app.models  # noqa: F401
from app.db.base import Base
from app.models import InterestItem, RecommendationHistory, User


@pytest.fixture
def db() -> Generator[Session]:
    engine = create_engine("sqlite://")

    try:
        with engine.begin() as connection:
            connection.exec_driver_sql("PRAGMA foreign_keys=ON")
            Base.metadata.create_all(connection)

        with Session(engine) as session:
            yield session
    finally:
        engine.dispose()


def make_user(db: Session) -> User:
    user = User(
        display_name="Recommendation History Test",
    )

    db.add(user)
    db.flush()

    return user


def make_history(
    db: Session,
    user: User,
) -> RecommendationHistory:
    history = RecommendationHistory(
        user_id=user.id,
        interest_text="ジャズ",
        liked_aspects="楽器の掛け合いが好き",
        analysis={
            "summary": "趣味の特徴を分析しました。",
            "features": ["楽器の掛け合い"],
            "basis": "user_comment",
        },
        recommendations=[
            {
                "candidate_id": 16,
                "name": "ジャズ鑑賞",
                "domain": "音楽",
                "recommendation_type": "same_genre",
                "reason": "即興演奏が特徴です。",
            },
            {
                "candidate_id": 7,
                "name": "ボルダリング",
                "domain": "スポーツ",
                "recommendation_type": "cross_genre",
                "reason": "試行錯誤が特徴です。",
            },
        ],
    )

    db.add(history)
    db.flush()

    return history


def test_create_recommendation_history(db: Session) -> None:
    user = make_user(db)
    history = make_history(db, user)

    history_id = history.id

    db.expire_all()

    saved = db.get(RecommendationHistory, history_id)

    assert saved is not None
    assert saved.id is not None
    assert saved.user_id == user.id
    assert saved.interest_text == "ジャズ"
    assert saved.liked_aspects == "楽器の掛け合いが好き"
    assert saved.schema_version == 1
    assert saved.created_at is not None

    assert saved.analysis["basis"] == "user_comment"

    assert [item["candidate_id"] for item in saved.recommendations] == [16, 7]


def test_history_accepts_null_reason_and_empty_results(
    db: Session,
) -> None:
    user = make_user(db)

    history = RecommendationHistory(
        user_id=user.id,
        interest_text="ジャズ",
        liked_aspects=None,
        analysis={
            "summary": "推薦可能な候補がありませんでした。",
            "features": [],
            "basis": "general_characteristics",
        },
        recommendations=[],
    )

    db.add(history)
    db.flush()

    history_id = history.id

    db.expire_all()

    saved = db.get(RecommendationHistory, history_id)

    assert saved is not None
    assert saved.liked_aspects is None
    assert saved.analysis["features"] == []
    assert saved.recommendations == []


def test_history_rejects_unknown_user(db: Session) -> None:
    history = RecommendationHistory(
        user_id=uuid4(),
        interest_text="ジャズ",
        liked_aspects=None,
        analysis={},
        recommendations=[],
    )

    db.add(history)

    with pytest.raises(IntegrityError):
        db.flush()

    db.rollback()


def test_history_survives_interest_item_changes(
    db: Session,
) -> None:
    user = make_user(db)

    item = InterestItem(
        user_id=user.id,
        name="ジャズ",
        category="music",
        comment="楽器の掛け合いが好き",
    )

    db.add(item)
    db.flush()

    history = make_history(db, user)
    history_id = history.id

    item.name = "クラシック"
    item.comment = None

    db.flush()

    db.delete(item)
    db.flush()

    db.expire_all()

    saved = db.get(RecommendationHistory, history_id)

    assert saved is not None
    assert saved.interest_text == "ジャズ"
    assert saved.liked_aspects == "楽器の掛け合いが好き"
    assert len(saved.recommendations) == 2


def test_user_deletion_cascades_only_owned_histories(
    db: Session,
) -> None:
    owner = make_user(db)
    other_user = make_user(db)

    owned_history = make_history(db, owner)
    other_history = make_history(db, other_user)

    owned_id = owned_history.id
    other_id = other_history.id

    db.commit()

    db.delete(owner)
    db.commit()

    db.expunge_all()

    assert db.get(RecommendationHistory, owned_id) is None
    assert db.get(RecommendationHistory, other_id) is not None


@pytest.mark.parametrize(
    "field",
    ["analysis", "recommendations"],
)
def test_history_rejects_null_result(
    db: Session,
    field: str,
) -> None:
    user = make_user(db)
    history = make_history(db, user)

    setattr(history, field, None)

    with pytest.raises(IntegrityError):
        db.flush()

    db.rollback()
