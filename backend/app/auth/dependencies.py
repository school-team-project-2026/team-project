from typing import Annotated
from uuid import UUID

from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.core.auth_http import (
    SESSION_COOKIE_NAME,
    AmbiguousAuthCookieError,
    get_auth_cookie,
)
from app.db.session import get_db
from app.services.session_service import authenticate_session

DbSession = Annotated[Session, Depends(get_db)]


def require_current_user_id(
    request: Request,
    db: DbSession,
) -> UUID:
    """有効なセッションから認証済みユーザーIDを取得する。"""

    try:
        token = get_auth_cookie(
            request,
            SESSION_COOKIE_NAME,
        )
    except AmbiguousAuthCookieError:
        raise HTTPException(
            status_code=401,
            detail="Authentication required.",
        ) from None

    if token is None:
        raise HTTPException(
            status_code=401,
            detail="Authentication required.",
        )

    user_id = authenticate_session(db, token)

    if user_id is None:
        raise HTTPException(
            status_code=401,
            detail="Authentication required.",
        )

    return user_id


CurrentUserId = Annotated[
    UUID,
    Depends(require_current_user_id),
]
