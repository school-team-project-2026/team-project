from typing import Annotated
from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    Request,
    Response,
    status,
)
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.auth.dependencies import (
    CurrentUserId,
    require_current_user_id,
)
from app.core.auth_http import require_csrf
from app.core.auth_route import PrivateRoute
from app.db.session import get_db
from app.models import RecommendationHistory
from app.routers.recommendations import (
    generate_recommendations,
    get_embedding_provider_factory,
    get_extractor,
)
from app.schemas.auth import AuthErrorResponse
from app.schemas.recommendation import (
    RecommendationUnavailableResponse,
)
from app.schemas.recommendation_history import (
    RecommendationHistoryRead,
    RecommendationHistoryRequest,
)

router = APIRouter(
    prefix="/recommendation-history",
    tags=["recommendation-history"],
    route_class=PrivateRoute,
)

DbSession = Annotated[Session, Depends(get_db)]


@router.post(
    "",
    response_model=RecommendationHistoryRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_csrf)],
    responses={
        401: {"model": AuthErrorResponse},
        403: {"model": AuthErrorResponse},
        503: {"model": RecommendationUnavailableResponse},
    },
    summary="推薦実行・履歴保存",
    description=(
        "認証済みユーザーに対して推薦を実行し、"
        "推薦時点の入力と結果を履歴として保存します。"
    ),
)
def create_recommendation_history(
    payload: RecommendationHistoryRequest,
    request: Request,
    user_id: CurrentUserId,
    db: DbSession,
) -> RecommendationHistoryRead:
    # 認証トランザクションを終了し、
    # AI処理中にセッション行のロックを保持しない。
    db.commit()

    try:
        extractor = get_extractor(payload)

        result = generate_recommendations(
            request=payload,
            session=db,
            extractor=extractor,
            embedding_provider_factory=(get_embedding_provider_factory()),
        )
    finally:
        # 推薦処理は読み取りのみ。
        # DBの読み取りトランザクションを終了する。
        db.rollback()

    try:
        # AI処理中にログアウト・期限切れ・
        # ユーザー無効化が発生していないか再確認する。
        current_user_id = require_current_user_id(
            request=request,
            db=db,
        )

        if current_user_id != user_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication required.",
            )

        history = RecommendationHistory(
            user_id=current_user_id,
            interest_text=payload.interest_text,
            liked_aspects=payload.liked_aspects,
            analysis=result.analysis.model_dump(mode="json"),
            recommendations=[
                item.model_dump(mode="json") for item in result.recommendations
            ],
            schema_version=1,
        )

        db.add(history)
        db.flush()
        db.refresh(history)

        response = RecommendationHistoryRead.model_validate(history)

        db.commit()

    except Exception:
        db.rollback()
        raise

    return response


@router.get(
    "",
    response_model=list[RecommendationHistoryRead],
    responses={
        401: {"model": AuthErrorResponse},
    },
    summary="推薦履歴一覧取得",
)
def list_recommendation_histories(
    user_id: CurrentUserId,
    db: DbSession,
    limit: Annotated[
        int,
        Query(ge=1, le=100),
    ] = 20,
    offset: Annotated[
        int,
        Query(ge=0, le=2_147_483_647),
    ] = 0,
) -> list[RecommendationHistoryRead]:
    statement = (
        select(RecommendationHistory)
        .where(RecommendationHistory.user_id == user_id)
        .order_by(
            RecommendationHistory.created_at.desc(),
            RecommendationHistory.id.desc(),
        )
        .limit(limit)
        .offset(offset)
    )

    histories = db.scalars(statement).all()

    result = [
        RecommendationHistoryRead.model_validate(history) for history in histories
    ]

    db.commit()

    return result


@router.get(
    "/{history_id}",
    response_model=RecommendationHistoryRead,
    responses={
        401: {"model": AuthErrorResponse},
        404: {"description": "Recommendation history not found."},
    },
    summary="推薦履歴詳細取得",
)
def get_recommendation_history(
    history_id: UUID,
    user_id: CurrentUserId,
    db: DbSession,
) -> RecommendationHistoryRead:
    statement = select(RecommendationHistory).where(
        RecommendationHistory.id == history_id,
        RecommendationHistory.user_id == user_id,
    )

    history = db.scalar(statement)

    if history is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Recommendation history not found.",
        )

    result = RecommendationHistoryRead.model_validate(history)

    db.commit()

    return result


@router.delete(
    "/{history_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    dependencies=[Depends(require_csrf)],
    responses={
        401: {"model": AuthErrorResponse},
        403: {"model": AuthErrorResponse},
        404: {"description": "Recommendation history not found."},
    },
    summary="推薦履歴削除",
)
def delete_recommendation_history(
    history_id: UUID,
    user_id: CurrentUserId,
    db: DbSession,
) -> Response:
    statement = (
        delete(RecommendationHistory)
        .where(
            RecommendationHistory.id == history_id,
            RecommendationHistory.user_id == user_id,
        )
        .returning(RecommendationHistory.id)
        .execution_options(
            synchronize_session="fetch",
        )
    )

    deleted_id = db.scalar(statement)

    if deleted_id is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Recommendation history not found.",
        )

    db.commit()

    return Response(
        status_code=status.HTTP_204_NO_CONTENT,
    )
