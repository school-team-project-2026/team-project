from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from app.auth.dependencies import CurrentUserId
from app.core.auth_http import require_csrf
from app.core.auth_route import PrivateRoute
from app.db.session import get_db
from app.models.post import Post, PostUpdateTimestamp
from app.schemas.post import PostCreate, PostRead, PostUpdate

router = APIRouter(
    prefix="/posts",
    tags=["posts"],
    route_class=PrivateRoute,
)

DbSession = Annotated[Session, Depends(get_db)]


def build_post_read(
    post: Post,
    current_user_id: UUID,
) -> PostRead:
    return PostRead(
        id=post.id,
        hobby_label=post.hobby_label,
        content=post.content,
        created_at=post.created_at,
        updated_at=post.updated_at,
        is_mine=post.author_user_id == current_user_id,
    )


@router.post(
    "",
    response_model=PostRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_csrf)],
    responses={
        401: {"description": "認証が必要です。"},
        403: {"description": "CSRF検証に失敗しました。"},
    },
)
def create_post(
    payload: PostCreate,
    user_id: CurrentUserId,
    session: DbSession,
) -> PostRead:
    post = Post(
        author_user_id=user_id,
        hobby_label=payload.hobby_label,
        content=payload.content,
    )

    try:
        session.add(post)
        session.flush()
        session.refresh(post)

        result = build_post_read(
            post,
            current_user_id=user_id,
        )

        session.commit()

    except Exception:
        session.rollback()
        raise

    return result


@router.get(
    "",
    response_model=list[PostRead],
    responses={
        401: {"description": "認証が必要です。"},
    },
)
def list_posts(
    user_id: CurrentUserId,
    session: DbSession,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0, le=2_147_483_647)] = 0,
) -> list[PostRead]:
    statement = (
        select(Post)
        .order_by(
            Post.created_at.desc(),
            Post.id.desc(),
        )
        .limit(limit)
        .offset(offset)
    )

    try:
        posts = session.scalars(statement).all()

        result = [
            build_post_read(
                post,
                current_user_id=user_id,
            )
            for post in posts
        ]

        session.commit()

    except Exception:
        session.rollback()
        raise

    return result


@router.get(
    "/{post_id}",
    response_model=PostRead,
    responses={
        401: {"description": "認証が必要です。"},
        404: {"description": "投稿が見つかりません。"},
    },
)
def get_post(
    post_id: UUID,
    user_id: CurrentUserId,
    session: DbSession,
) -> PostRead:
    try:
        post = session.get(Post, post_id)

        if post is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Post not found.",
            )

        result = build_post_read(
            post,
            current_user_id=user_id,
        )

        session.commit()

    except Exception:
        session.rollback()
        raise

    return result


@router.patch(
    "/{post_id}",
    response_model=PostRead,
    dependencies=[Depends(require_csrf)],
    responses={
        401: {"description": "認証が必要です。"},
        403: {"description": "CSRF検証に失敗しました。"},
        404: {"description": "投稿が見つかりません。"},
    },
)
def update_post(
    post_id: UUID,
    payload: PostUpdate,
    user_id: CurrentUserId,
    session: DbSession,
) -> PostRead:
    statement = (
        update(Post)
        .where(
            Post.id == post_id,
            Post.author_user_id == user_id,
        )
        .values(
            **payload,
            updated_at=PostUpdateTimestamp(Post.updated_at),
        )
        .returning(Post)
        .execution_options(
            synchronize_session="fetch",
            populate_existing=True,
        )
    )

    try:
        post = session.execute(
            statement,
        ).scalar_one_or_none()

        if post is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Post not found.",
            )

        result = build_post_read(
            post,
            current_user_id=user_id,
        )

        session.commit()

    except Exception:
        session.rollback()
        raise

    return result


@router.delete(
    "/{post_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_csrf)],
    responses={
        401: {"description": "認証が必要です。"},
        403: {"description": "CSRF検証に失敗しました。"},
        404: {"description": "投稿が見つかりません。"},
    },
)
def delete_post(
    post_id: UUID,
    user_id: CurrentUserId,
    session: DbSession,
) -> Response:
    statement = (
        delete(Post)
        .where(
            Post.id == post_id,
            Post.author_user_id == user_id,
        )
        .returning(Post.id)
        .execution_options(
            synchronize_session="fetch",
        )
    )

    try:
        deleted_id = session.execute(
            statement,
        ).scalar_one_or_none()

        if deleted_id is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Post not found.",
            )

        session.commit()

    except Exception:
        session.rollback()
        raise

    return Response(
        status_code=status.HTTP_204_NO_CONTENT,
    )
