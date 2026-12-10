from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Path,
    Response,
    status,
)
from sqlalchemy import delete, select, update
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
    InterestItemUpdate,
)

router = APIRouter(
    prefix="/interest-items",
    tags=["interest-items"],
    route_class=PrivateRoute,
)

DbSession = Annotated[Session, Depends(get_db)]

InterestItemId = Annotated[
    int,
    Path(
        ge=1,
        le=2_147_483_647,
    ),
]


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


@router.get(
    "/{item_id}",
    response_model=InterestItemRead,
    responses={
        401: {"model": AuthErrorResponse},
        404: {"description": "Interest item not found."},
    },
)
def get_interest_item(
    item_id: InterestItemId,
    user_id: CurrentUserId,
    session: DbSession,
) -> InterestItemRead:
    statement = select(InterestItem).where(
        InterestItem.id == item_id,
        InterestItem.user_id == user_id,
    )

    item = session.scalar(statement)

    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Interest item not found.",
        )

    result = InterestItemRead.model_validate(item)

    session.commit()

    return result


@router.patch(
    "/{item_id}",
    response_model=InterestItemRead,
    dependencies=[Depends(require_csrf)],
    responses={
        401: {"model": AuthErrorResponse},
        403: {"model": AuthErrorResponse},
        404: {"description": "Interest item not found."},
    },
)
def update_interest_item(
    item_id: InterestItemId,
    payload: InterestItemUpdate,
    user_id: CurrentUserId,
    session: DbSession,
) -> InterestItemRead:
    statement = (
        update(InterestItem)
        .where(
            InterestItem.id == item_id,
            InterestItem.user_id == user_id,
        )
        .values(**payload)
        .returning(InterestItem)
        .execution_options(
            synchronize_session="fetch",
            populate_existing=True,
        )
    )

    item = session.scalar(statement)

    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Interest item not found.",
        )

    result = InterestItemRead.model_validate(item)

    session.commit()

    return result


@router.delete(
    "/{item_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    dependencies=[Depends(require_csrf)],
    responses={
        401: {"model": AuthErrorResponse},
        403: {"model": AuthErrorResponse},
        404: {"description": "Interest item not found."},
    },
)
def delete_interest_item(
    item_id: InterestItemId,
    user_id: CurrentUserId,
    session: DbSession,
) -> Response:
    statement = (
        delete(InterestItem)
        .where(
            InterestItem.id == item_id,
            InterestItem.user_id == user_id,
        )
        .returning(InterestItem.id)
        .execution_options(
            synchronize_session="fetch",
        )
    )

    deleted_id = session.scalar(statement)

    if deleted_id is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Interest item not found.",
        )

    session.commit()

    return Response(
        status_code=status.HTTP_204_NO_CONTENT,
    )
