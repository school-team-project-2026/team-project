from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import (
    Select,
    String,
    and_,
    case,
    cast,
    delete,
    func,
    or_,
    select,
    update,
)
from sqlalchemy.orm import Session

from app.auth.dependencies import CurrentUserId
from app.core.auth_http import require_csrf
from app.core.auth_route import PrivateRoute
from app.db.session import get_db
from app.models.post import Post, PostUpdateTimestamp
from app.models.post_like import PostLike
from app.schemas.post import (
    HobbyLabel,
    PostCreate,
    PostFeedRead,
    PostLikeRead,
    PostRead,
    PostRecommendationShareCreate,
    PostUpdate,
    SharedRecommendationRead,
)
from app.services.post_feed_cursor import (
    MAX_CURSOR_LENGTH,
    decode_post_feed_cursor,
    encode_post_feed_cursor,
)
from app.services.recommendation_sharing import (
    InvalidRecommendationSnapshotError,
    RecommendationShareNotFoundError,
    load_shared_recommendation,
)

router = APIRouter(
    prefix="/posts",
    tags=["posts"],
    route_class=PrivateRoute,
)

DbSession = Annotated[Session, Depends(get_db)]


def build_post_read(
    post: Post,
    current_user_id: UUID,
    *,
    like_count: int,
    is_liked: bool,
) -> PostRead:
    shared_recommendation = None

    if post.shared_candidate_id is not None:
        shared_recommendation = SharedRecommendationRead(
            candidate_id=post.shared_candidate_id,
            name=post.shared_candidate_name,
            domain=post.shared_candidate_domain,
        )

    return PostRead(
        id=post.id,
        hobby_label=post.hobby_label,
        content=post.content,
        created_at=post.created_at,
        updated_at=post.updated_at,
        is_mine=post.author_user_id == current_user_id,
        like_count=like_count,
        is_liked=is_liked,
        shared_recommendation=shared_recommendation,
    )


def post_read_statement(
    current_user_id: UUID,
) -> Select[tuple[Post, int, bool]]:
    like_count = (
        select(func.count())
        .select_from(PostLike)
        .where(
            PostLike.post_id == Post.id,
        )
        .correlate(Post)
        .scalar_subquery()
        .label("like_count")
    )

    is_liked = (
        select(PostLike.post_id)
        .where(
            PostLike.post_id == Post.id,
            PostLike.user_id == current_user_id,
        )
        .correlate(Post)
        .exists()
        .label("is_liked")
    )

    return select(
        Post,
        like_count,
        is_liked,
    )


def load_post_read(
    session: Session,
    *,
    post_id: UUID,
    current_user_id: UUID,
) -> PostRead:
    row = session.execute(
        post_read_statement(current_user_id).where(Post.id == post_id),
    ).one_or_none()

    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found.",
        )

    post, like_count, is_liked = row

    return build_post_read(
        post,
        current_user_id=current_user_id,
        like_count=like_count,
        is_liked=is_liked,
    )


def set_post_like_state(
    session: Session,
    *,
    post_id: UUID,
    user_id: UUID,
    is_liked: bool,
) -> PostLikeRead:
    try:
        existing_post_id = session.scalar(
            select(Post.id).where(Post.id == post_id).with_for_update(),
        )

        if existing_post_id is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Post not found.",
            )

        existing_like = session.get(
            PostLike,
            (post_id, user_id),
        )

        if is_liked and existing_like is None:
            session.add(
                PostLike(
                    post_id=post_id,
                    user_id=user_id,
                ),
            )

        elif not is_liked and existing_like is not None:
            session.delete(existing_like)

        session.flush()

        like_count = (
            session.scalar(
                select(func.count())
                .select_from(PostLike)
                .where(PostLike.post_id == post_id),
            )
            or 0
        )

        result = PostLikeRead(
            post_id=post_id,
            like_count=like_count,
            is_liked=is_liked,
        )

        session.commit()

    except Exception:
        session.rollback()
        raise

    return result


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
            like_count=0,
            is_liked=False,
        )

        session.commit()

    except Exception:
        session.rollback()
        raise

    return result


@router.post(
    "/recommendation-shares",
    response_model=PostRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_csrf)],
    responses={
        401: {"description": "認証が必要です。"},
        403: {"description": "CSRF検証に失敗しました。"},
        404: {"description": "推薦結果が見つかりません。"},
        409: {"description": "推薦結果を共有できません。"},
    },
    summary="推薦結果をSNSに共有",
)
def share_recommendation(
    payload: PostRecommendationShareCreate,
    user_id: CurrentUserId,
    session: DbSession,
) -> PostRead:
    try:
        shared = load_shared_recommendation(
            session,
            history_id=payload.history_id,
            user_id=user_id,
            candidate_id=payload.candidate_id,
        )

        post = Post(
            author_user_id=user_id,
            hobby_label=shared.domain,
            content=payload.content,
            shared_candidate_id=shared.candidate_id,
            shared_candidate_name=shared.name,
            shared_candidate_domain=shared.domain,
        )

        session.add(post)
        session.flush()
        session.refresh(post)

        result = build_post_read(
            post,
            current_user_id=user_id,
            like_count=0,
            is_liked=False,
        )

        session.commit()

    except RecommendationShareNotFoundError:
        session.rollback()

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Recommendation not found.",
        ) from None

    except InvalidRecommendationSnapshotError:
        session.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Recommendation cannot be shared.",
        ) from None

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
        post_read_statement(user_id)
        .order_by(
            Post.created_at.desc(),
            Post.id.desc(),
        )
        .limit(limit)
        .offset(offset)
    )

    try:
        rows = session.execute(statement).all()

        result = [
            build_post_read(
                post,
                current_user_id=user_id,
                like_count=like_count,
                is_liked=is_liked,
            )
            for post, like_count, is_liked in rows
        ]

        session.commit()

    except Exception:
        session.rollback()
        raise

    return result


@router.get(
    "/feed",
    response_model=PostFeedRead,
    responses={
        401: {"description": "認証が必要です。"},
        422: {"description": "検索条件またはカーソルが不正です。"},
    },
)
def list_post_feed(
    user_id: CurrentUserId,
    session: DbSession,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    hobby_label: Annotated[HobbyLabel | None, Query()] = None,
    cursor: Annotated[
        str | None,
        Query(min_length=1, max_length=MAX_CURSOR_LENGTH),
    ] = None,
) -> PostFeedRead:
    try:
        statement = post_read_statement(user_id)

        is_sqlite = session.get_bind().dialect.name == "sqlite"

        created_at_key = Post.created_at

        if is_sqlite:
            raw_timestamp = cast(Post.created_at, String)

            created_at_key = case(
                (
                    func.length(raw_timestamp) == 19,
                    raw_timestamp + ".000000",
                ),
                else_=func.substr(
                    raw_timestamp + "000000",
                    1,
                    26,
                    type_=String,
                ),
            )

        if hobby_label is not None:
            statement = statement.where(
                Post.hobby_label == hobby_label,
            )

        if cursor is not None:
            try:
                position = decode_post_feed_cursor(
                    cursor,
                    hobby_label=hobby_label,
                )
            except ValueError as exc:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    detail="Invalid cursor.",
                ) from exc

            cursor_timestamp = position.created_at

            if is_sqlite:
                cursor_timestamp = position.created_at.replace(
                    tzinfo=None,
                ).isoformat(
                    sep=" ",
                    timespec="microseconds",
                )

            statement = statement.where(
                or_(
                    created_at_key < cursor_timestamp,
                    and_(
                        created_at_key == cursor_timestamp,
                        Post.id < position.post_id,
                    ),
                ),
            )

        statement = statement.order_by(
            created_at_key.desc(),
            Post.id.desc(),
        ).limit(limit + 1)

        rows = session.execute(statement).all()

        has_next_page = len(rows) > limit
        page_rows = rows[:limit]

        next_cursor = None

        if has_next_page:
            last_post = page_rows[-1][0]

            next_cursor = encode_post_feed_cursor(
                created_at=last_post.created_at,
                post_id=last_post.id,
                hobby_label=hobby_label,
            )

        result = PostFeedRead(
            items=[
                build_post_read(
                    post,
                    current_user_id=user_id,
                    like_count=like_count,
                    is_liked=is_liked,
                )
                for post, like_count, is_liked in page_rows
            ],
            next_cursor=next_cursor,
        )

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
        result = load_post_read(
            session,
            post_id=post_id,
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

        result = load_post_read(
            session,
            post_id=post_id,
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


@router.put(
    "/{post_id}/like",
    response_model=PostLikeRead,
    dependencies=[Depends(require_csrf)],
    responses={
        401: {"description": "認証が必要です。"},
        403: {"description": "CSRF検証に失敗しました。"},
        404: {"description": "投稿が見つかりません。"},
    },
)
def like_post(
    post_id: UUID,
    user_id: CurrentUserId,
    session: DbSession,
) -> PostLikeRead:
    return set_post_like_state(
        session,
        post_id=post_id,
        user_id=user_id,
        is_liked=True,
    )


@router.delete(
    "/{post_id}/like",
    response_model=PostLikeRead,
    dependencies=[Depends(require_csrf)],
    responses={
        401: {"description": "認証が必要です。"},
        403: {"description": "CSRF検証に失敗しました。"},
        404: {"description": "投稿が見つかりません。"},
    },
)
def unlike_post(
    post_id: UUID,
    user_id: CurrentUserId,
    session: DbSession,
) -> PostLikeRead:
    return set_post_like_state(
        session,
        post_id=post_id,
        user_id=user_id,
        is_liked=False,
    )
