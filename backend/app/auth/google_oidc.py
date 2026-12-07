from dataclasses import dataclass, field

import httpx2
from authlib.integrations.httpx_client import OAuth2Client, OAuthError

from app.core.config import settings
from app.services.oidc_flow_service import (
    ConsumedOIDCFlow,
    CreatedOIDCFlow,
)

GOOGLE_DISCOVERY_URL = "https://accounts.google.com/.well-known/openid-configuration"

GOOGLE_AUTHORIZATION_ENDPOINT = "https://accounts.google.com/o/oauth2/v2/auth"

GOOGLE_SCOPE = "openid profile email"
GOOGLE_ISSUER = "https://accounts.google.com"

GOOGLE_TOKEN_ENDPOINT = "https://oauth2.googleapis.com/token"

HTTP_TIMEOUT = 10.0


class GoogleOIDCError(Exception):
    """Google OIDC関連の基底例外。"""


class GoogleOIDCConfigurationError(GoogleOIDCError):
    """Google OIDCの設定が不足している場合。"""


class GoogleTokenExchangeError(GoogleOIDCError):
    """GoogleとのToken交換に失敗した場合。"""


@dataclass(frozen=True)
class UnverifiedGoogleToken:
    id_token: str = field(repr=False)


def _build_oauth_client() -> OAuth2Client:
    client_id = settings.google_client_id
    client_secret = settings.google_client_secret

    if not client_id or client_secret is None or not client_secret.get_secret_value():
        raise GoogleOIDCConfigurationError("Google OIDC is not configured.")

    return OAuth2Client(
        client_id=client_id,
        client_secret=client_secret.get_secret_value(),
        scope=GOOGLE_SCOPE,
        redirect_uri=settings.google_redirect_uri,
        code_challenge_method="S256",
        token_endpoint_auth_method="client_secret_post",
        timeout=HTTP_TIMEOUT,
        follow_redirects=False,
    )


def build_authorization_url(
    flow: CreatedOIDCFlow,
) -> str:
    """作成済みOIDC FlowからGoogle認証URLを生成する。"""
    with _build_oauth_client() as client:
        authorization_url, _ = client.create_authorization_url(
            GOOGLE_AUTHORIZATION_ENDPOINT,
            response_type="code",
            state=flow.state,
            nonce=flow.nonce,
            code_verifier=flow.code_verifier,
        )

    return authorization_url


def _validate_token_response(
    response: httpx2.Response,
) -> httpx2.Response:
    """Token Endpointの応答形式を確認する。"""
    response.raise_for_status()

    if not isinstance(response.json(), dict):
        raise GoogleTokenExchangeError("Invalid Google token response.")

    return response


def exchange_authorization_code(
    code: str,
    flow: ConsumedOIDCFlow,
) -> UnverifiedGoogleToken:
    """認可コードを未検証のID Tokenへ交換する。"""
    if not code or not code.strip():
        raise GoogleTokenExchangeError("Authorization code is missing.")

    try:
        with _build_oauth_client() as client:
            client.register_compliance_hook(
                "access_token_response",
                _validate_token_response,
            )

            token = client.fetch_token(
                GOOGLE_TOKEN_ENDPOINT,
                grant_type="authorization_code",
                code=code,
                code_verifier=flow.code_verifier,
            )

    except (
        OAuthError,
        httpx2.HTTPError,
        ValueError,
        TypeError,
        OverflowError,
    ) as exc:
        raise GoogleTokenExchangeError(
            "Google token exchange failed.",
        ) from exc
    id_token = token.get("id_token")

    if not isinstance(id_token, str) or not id_token.strip():
        raise GoogleTokenExchangeError("Google ID token is missing or invalid.")

    return UnverifiedGoogleToken(
        id_token=id_token,
    )
