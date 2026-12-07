from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.google_discovery import (
    GoogleDiscoveryError,
    fetch_google_signing_keys,
)
from app.auth.google_id_token import (
    GoogleIDTokenError,
    verify_google_id_token,
)
from app.auth.google_oidc import (
    GoogleOIDCConfigurationError,
    GoogleTokenExchangeError,
    build_authorization_url,
    exchange_authorization_code,
)
from app.core.auth_http import (
    OIDC_FLOW_COOKIE_NAME,
    SESSION_COOKIE_NAME,
    AmbiguousAuthCookieError,
    clear_oidc_flow_cookie,
    clear_session_cookie,
    get_auth_cookie,
    require_csrf,
    set_oidc_flow_cookie,
    set_session_cookie,
)
from app.core.auth_paths import (
    AUTH_PREFIX,
    GOOGLE_CALLBACK_ROUTE,
)
from app.core.auth_route import AuthRoute
from app.core.config import settings
from app.core.tokens import generate_token
from app.db.session import get_db
from app.models import User
from app.schemas.auth import (
    AuthErrorResponse,
    CurrentUserResponse,
    GoogleStartRequest,
    GoogleStartResponse,
)
from app.services.authentication_service import (
    GoogleIdentityConflictError,
    authenticate_google_user,
)
from app.services.invitation_service import (
    InvitationUnavailableError,
    find_active_invitation_id,
)
from app.services.oidc_flow_service import (
    OIDCFlowUnavailableError,
    consume_oidc_flow,
    create_oidc_flow,
)
from app.services.session_service import (
    SessionUnavailableError,
    authenticate_session,
    revoke_session,
)

router = APIRouter(
    prefix=AUTH_PREFIX,
    tags=["Authentication"],
    route_class=AuthRoute,
)


@router.post(
    "/google/start",
    response_model=GoogleStartResponse,
    dependencies=[Depends(require_csrf)],
    responses={
        403: {"model": AuthErrorResponse},
        422: {"model": AuthErrorResponse},
        503: {"model": AuthErrorResponse},
    },
)
def start_google_authentication(
    body: GoogleStartRequest,
    response: Response,
    db: Annotated[Session, Depends(get_db)],
) -> GoogleStartResponse:
    browser_token = generate_token()

    try:
        with db.begin():
            invitation_id = None

            if body.invitation_token is not None:
                invitation_id = find_active_invitation_id(
                    db,
                    body.invitation_token.get_secret_value(),
                )

                if invitation_id is None:
                    raise HTTPException(
                        status_code=403,
                        detail="Invitation is unavailable.",
                    )

            flow = create_oidc_flow(
                db,
                browser_token,
                invitation_id=invitation_id,
            )

            authorization_url = build_authorization_url(flow)

    except GoogleOIDCConfigurationError:
        raise HTTPException(
            status_code=503,
            detail="Google authentication is unavailable.",
        ) from None

    set_oidc_flow_cookie(
        response,
        browser_token,
        flow.expires_at,
    )

    return GoogleStartResponse(
        authorization_url=authorization_url,
    )


def _callback_redirect(
    result: str,
    *,
    clear_flow: bool = False,
) -> RedirectResponse:
    response = RedirectResponse(
        url=f"{settings.frontend_origin}/?auth={result}",
        status_code=303,
    )

    if clear_flow:
        clear_oidc_flow_cookie(response)

    return response


@router.get(
    GOOGLE_CALLBACK_ROUTE,
    response_class=RedirectResponse,
    response_model=None,
)
def google_callback(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
) -> RedirectResponse:
    states = request.query_params.getlist("state")
    codes = request.query_params.getlist("code")
    errors = request.query_params.getlist("error")

    try:
        browser_token = get_auth_cookie(
            request,
            OIDC_FLOW_COOKIE_NAME,
        )
    except AmbiguousAuthCookieError:
        return _callback_redirect("invalid_flow")

    # stateとブラウザCookieの存在確認
    if len(states) != 1 or not browser_token:
        return _callback_redirect("invalid_flow")

    # codeまたはerrorのいずれか一方のみを許可
    if (len(codes), len(errors)) not in {(1, 0), (0, 1)}:
        return _callback_redirect("invalid_flow")

    if codes and not codes[0].strip():
        return _callback_redirect("invalid_flow")

    if errors and not errors[0].strip():
        return _callback_redirect("invalid_flow")

    state = states[0]

    # Transaction 1: OIDC Flowを消費する
    try:
        with db.begin():
            flow = consume_oidc_flow(
                db,
                state,
                browser_token,
            )

    except OIDCFlowUnavailableError:
        return _callback_redirect("invalid_flow")

    # ここから先はFlow消費済み
    if errors:
        result = "cancelled" if errors[0] == "access_denied" else "failed"

        return _callback_redirect(
            result,
            clear_flow=True,
        )

    client_id = settings.google_client_id

    if not client_id:
        return _callback_redirect(
            "unavailable",
            clear_flow=True,
        )

    # DBトランザクション外でGoogleと通信
    try:
        token = exchange_authorization_code(
            codes[0],
            flow,
        )

        signing_keys = fetch_google_signing_keys()

        identity = verify_google_id_token(
            token.id_token,
            client_id=client_id,
            expected_nonce=flow.nonce,
            jwks=signing_keys,
        )

    except GoogleOIDCConfigurationError:
        return _callback_redirect(
            "unavailable",
            clear_flow=True,
        )

    except (
        GoogleTokenExchangeError,
        GoogleDiscoveryError,
        GoogleIDTokenError,
    ):
        return _callback_redirect(
            "failed",
            clear_flow=True,
        )

    # Transaction 2: ユーザー認証・登録・Session発行
    try:
        with db.begin():
            authentication = authenticate_google_user(
                db,
                identity,
                invitation_id=flow.invitation_id,
            )

    except InvitationUnavailableError:
        return _callback_redirect(
            "invitation_unavailable",
            clear_flow=True,
        )

    except GoogleIdentityConflictError:
        return _callback_redirect(
            "conflict",
            clear_flow=True,
        )

    except SessionUnavailableError:
        return _callback_redirect(
            "account_unavailable",
            clear_flow=True,
        )

    # Commit成功後にSession Cookieを発行
    response = _callback_redirect(
        "success",
        clear_flow=True,
    )

    set_session_cookie(
        response,
        authentication.session.token,
        authentication.session.expires_at,
    )

    return response


@router.get(
    "/me",
    response_model=CurrentUserResponse,
    responses={
        401: {"model": AuthErrorResponse},
    },
)
def get_current_user(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
) -> CurrentUserResponse:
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

    with db.begin():
        user_id = authenticate_session(db, token)

        if user_id is None:
            raise HTTPException(
                status_code=401,
                detail="Authentication required.",
            )

        user = db.execute(
            select(User.id, User.display_name).where(
                User.id == user_id,
                User.is_active.is_(True),
            )
        ).one_or_none()

        if user is None:
            raise HTTPException(
                status_code=401,
                detail="Authentication required.",
            )

        result = CurrentUserResponse(
            id=user.id,
            display_name=user.display_name,
        )

    return result


@router.post(
    "/logout",
    status_code=204,
    response_class=Response,
    dependencies=[Depends(require_csrf)],
    responses={
        400: {"model": AuthErrorResponse},
        403: {"model": AuthErrorResponse},
    },
)
def logout(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
) -> Response:
    try:
        token = get_auth_cookie(
            request,
            SESSION_COOKIE_NAME,
        )
    except AmbiguousAuthCookieError:
        raise HTTPException(
            status_code=400,
            detail="Ambiguous authentication cookie.",
        ) from None

    if token is not None:
        with db.begin():
            revoke_session(db, token)

    response = Response(status_code=204)

    clear_session_cookie(response)

    return response
