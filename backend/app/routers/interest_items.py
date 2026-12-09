from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.dependencies import CurrentUserId
from app.core.auth_http import require_csrf
from app.core.auth_route import PrivateRoute
from app.db.session import get_db
from app.models.interest_item import InterestItem
from app.schemas.auth import AuthErrorResponse
from app.schemas.interest_item import (
    InterestItemCreate,
    InterestItemRead,
)

router = APIRouter(
    prefix="/interest-items",
    tags=["interest-items"],
    route_class=PrivateRoute,
)

DbSession = Annotated[Session, Depends(get_db)]


@router.post(
    "",
    response_model=InterestItemRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_csrf)],
    responses={
        401: {"model": AuthErrorResponse},
        403: {"model": AuthErrorResponse},
    },
)
def create_interest_item(
    payload: InterestItemCreate,
    user_id: CurrentUserId,
    session: DbSession,
) -> InterestItemRead:
    item = InterestItem(
        user_id=user_id,
        name=payload.name,
        category=payload.category,
        comment=payload.comment,
    )

    session.add(item)
    session.flush()
    session.refresh(item)

    result = InterestItemRead.model_validate(item)

    session.commit()

    return result


@router.get(
    "",
    response_model=list[InterestItemRead],
    responses={
        401: {"model": AuthErrorResponse},
    },
)
def list_interest_items(
    user_id: CurrentUserId,
    session: DbSession,
) -> list[InterestItemRead]:
    statement = (
        select(InterestItem)
        .where(InterestItem.user_id == user_id)
        .order_by(
            InterestItem.created_at.desc(),
            InterestItem.id.desc(),
        )
    )

    items = session.scalars(statement).all()

    result = [InterestItemRead.model_validate(item) for item in items]

    session.commit()

    return result
