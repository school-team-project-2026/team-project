from datetime import UTC, datetime

from fastapi import HTTPException, Request, Response

from app.core.auth_paths import GOOGLE_CALLBACK_PATH
from app.core.config import settings

SESSION_COOKIE_NAME = "hobbix_session"
SESSION_COOKIE_PATH = "/"

OIDC_FLOW_COOKIE_NAME = "hobbix_oidc_flow"
OIDC_FLOW_COOKIE_PATH = GOOGLE_CALLBACK_PATH
CSRF_HEADER_NAME = "X-Hobbix-CSRF"
CSRF_HEADER_VALUE = "1"


def _utc_now() -> datetime:
    return datetime.now(UTC)


def _remaining_seconds(expires_at: datetime) -> int:
    if expires_at.utcoffset() is None:
        raise ValueError("Cookie expiration must be timezone-aware.")

    return max(
        0,
        int((expires_at - _utc_now()).total_seconds()),
    )


def _set_auth_cookie(
    response: Response,
    *,
    name: str,
    token: str,
    path: str,
    expires_at: datetime,
) -> None:
    max_age = _remaining_seconds(expires_at)

    response.set_cookie(
        key=name,
        value=token,
        max_age=max_age,
        expires=expires_at.astimezone(UTC),
        path=path,
        secure=settings.auth_cookie_secure,
        httponly=True,
        samesite="lax",
    )


def _delete_auth_cookie(
    response: Response,
    *,
    name: str,
    path: str,
) -> None:
    response.delete_cookie(
        key=name,
        path=path,
        secure=settings.auth_cookie_secure,
        httponly=True,
        samesite="lax",
    )


def set_session_cookie(
    response: Response,
    token: str,
    expires_at: datetime,
) -> None:
    _set_auth_cookie(
        response,
        name=SESSION_COOKIE_NAME,
        token=token,
        path=SESSION_COOKIE_PATH,
        expires_at=expires_at,
    )


def clear_session_cookie(response: Response) -> None:
    _delete_auth_cookie(
        response,
        name=SESSION_COOKIE_NAME,
        path=SESSION_COOKIE_PATH,
    )


def set_oidc_flow_cookie(
    response: Response,
    token: str,
    expires_at: datetime,
) -> None:
    _set_auth_cookie(
        response,
        name=OIDC_FLOW_COOKIE_NAME,
        token=token,
        path=OIDC_FLOW_COOKIE_PATH,
        expires_at=expires_at,
    )


def clear_oidc_flow_cookie(response: Response) -> None:
    _delete_auth_cookie(
        response,
        name=OIDC_FLOW_COOKIE_NAME,
        path=OIDC_FLOW_COOKIE_PATH,
    )


def require_csrf(request: Request) -> None:
    origins = request.headers.getlist("origin")
    csrf_values = request.headers.getlist(CSRF_HEADER_NAME)

    if origins != [settings.frontend_origin] or csrf_values != [CSRF_HEADER_VALUE]:
        raise HTTPException(
            status_code=403,
            detail="CSRF validation failed.",
            headers={"Cache-Control": "no-store"},
        )


def prevent_auth_caching(response: Response) -> None:
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"


class AmbiguousAuthCookieError(Exception):
    """同名の認証Cookieが複数存在する。"""


def get_auth_cookie(
    request: Request,
    cookie_name: str,
) -> str | None:
    """重複を検査したうえで認証Cookieを取得する。"""

    values: list[str] = []

    for header in request.headers.getlist("cookie"):
        for item in header.split(";"):
            name, separator, value = item.partition("=")

            if name.strip() != cookie_name:
                continue

            if not separator:
                values.append("")
                continue

            value = value.strip()

            if len(value) >= 2 and value.startswith('"') and value.endswith('"'):
                value = value[1:-1]

            values.append(value)

            if len(values) > 1:
                raise AmbiguousAuthCookieError(
                    "Ambiguous authentication cookie.",
                )

    if len(values) > 1:
        raise AmbiguousAuthCookieError(
            "Ambiguous authentication cookie.",
        )

    if not values:
        return None

    return values[0]
