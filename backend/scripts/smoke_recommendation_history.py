from unittest.mock import patch
from uuid import uuid4

from fastapi import HTTPException, Request
from sqlalchemy import create_engine, delete, func, select, text
from sqlalchemy.orm import sessionmaker

from app.auth.dependencies import require_current_user_id
from app.db.session import database_url
from app.models import RecommendationHistory, User
from app.routers.recommendation_history import (
    create_recommendation_history,
)
from app.schemas.recommendation import RecommendationResponse
from app.schemas.recommendation_history import (
    RecommendationHistoryRequest,
)
from app.services.session_service import (
    create_session,
    revoke_session,
)

EXPECTED_REVISION = "81cb6436ee18"


def make_request(token: str) -> Request:
    return Request(
        {
            "type": "http",
            "method": "POST",
            "path": "/recommendation-history",
            "headers": [
                (
                    b"cookie",
                    f"hobbix_session={token}".encode(),
                ),
            ],
        }
    )


def make_result() -> RecommendationResponse:
    return RecommendationResponse(
        analysis={
            "summary": "推薦候補を検索しました。",
            "features": [],
            "basis": "general_characteristics",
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


def main() -> None:
    engine = create_engine(
        database_url,
        hide_parameters=True,
        connect_args={
            "options": ("-c statement_timeout=5000 -c lock_timeout=3000"),
        },
    )

    sessions = sessionmaker(
        bind=engine,
        expire_on_commit=False,
    )

    user_id = uuid4()

    try:
        with sessions() as db:
            revisions = db.scalars(
                text("SELECT version_num FROM alembic_version")
            ).all()

            assert revisions == [EXPECTED_REVISION]

        print("[PASS] Migration revision")

        try:
            # 検証専用ユーザーとセッションを作成する。
            with sessions() as db:
                user = User(
                    id=user_id,
                    display_name="History Smoke Test",
                )

                db.add(user)
                db.flush()

                normal_session = create_session(db, user_id)
                revoked_session = create_session(db, user_id)

                db.commit()

            payload = RecommendationHistoryRequest(
                interest_text="ジャズ",
            )

            expected_result = make_result()

            # 正常系：推薦履歴の保存。
            with (
                sessions() as db,
                patch(
                    "app.routers.recommendation_history.get_extractor",
                    return_value=None,
                ),
                patch(
                    "app.routers.recommendation_history.generate_recommendations",
                    return_value=expected_result,
                ),
            ):
                request = make_request(normal_session.token)

                authenticated_user_id = require_current_user_id(
                    request=request,
                    db=db,
                )

                result = create_recommendation_history(
                    payload=payload,
                    request=request,
                    user_id=authenticated_user_id,
                    db=db,
                )

                history_id = result.id

            print("[PASS] History creation")

            # 別のDB Sessionから保存内容を確認する。
            with sessions() as db:
                history = db.get(
                    RecommendationHistory,
                    history_id,
                )

                assert history is not None
                assert history.user_id == user_id
                assert history.interest_text == "ジャズ"
                assert history.liked_aspects is None
                assert history.schema_version == 1
                assert history.created_at.utcoffset() is not None

                assert history.analysis == (
                    expected_result.analysis.model_dump(mode="json")
                )

                assert history.recommendations == [
                    item.model_dump(mode="json")
                    for item in expected_result.recommendations
                ]

            print("[PASS] Persisted JSON snapshot")

            # 推薦処理中に別接続から失効させる。
            def generate_with_logout(**kwargs):
                recommendation_db = kwargs["session"]

                assert not recommendation_db.in_transaction()

                recommendation_pid = recommendation_db.scalar(
                    text("SELECT pg_backend_pid()")
                )

                with sessions() as logout_db:
                    logout_pid = logout_db.scalar(text("SELECT pg_backend_pid()"))

                    assert recommendation_pid != logout_pid

                    assert revoke_session(
                        logout_db,
                        revoked_session.token,
                    )

                    logout_db.commit()

                print("[PASS] Logout during recommendation")

                return expected_result

            with (
                sessions() as db,
                patch(
                    "app.routers.recommendation_history.get_extractor",
                    return_value=None,
                ),
                patch(
                    "app.routers.recommendation_history.generate_recommendations",
                    side_effect=generate_with_logout,
                ),
            ):
                request = make_request(revoked_session.token)

                authenticated_user_id = require_current_user_id(
                    request=request,
                    db=db,
                )

                try:
                    create_recommendation_history(
                        payload=payload,
                        request=request,
                        user_id=authenticated_user_id,
                        db=db,
                    )
                except HTTPException as exc:
                    assert exc.status_code == 401
                else:
                    raise AssertionError("Revoked session must be rejected.")

            print("[PASS] Revoked session rejected")

            with sessions() as db:
                count = db.scalar(
                    select(func.count())
                    .select_from(RecommendationHistory)
                    .where(RecommendationHistory.user_id == user_id)
                )

                assert count == 1

            print("[PASS] Failed history was not saved")

        finally:
            # 今回作成したユーザーだけを削除する。
            with sessions() as db:
                db.execute(delete(User).where(User.id == user_id))

                db.commit()

            # CASCADEによる履歴削除を別接続から確認する。
            with sessions() as db:
                count = db.scalar(
                    select(func.count())
                    .select_from(RecommendationHistory)
                    .where(RecommendationHistory.user_id == user_id)
                )

                assert count == 0

            print("[PASS] Cascade cleanup")

    finally:
        engine.dispose()

    print("Recommendation history smoke test completed.")


if __name__ == "__main__":
    main()
