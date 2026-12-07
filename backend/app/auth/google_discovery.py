from typing import Any

import httpx2

GOOGLE_DISCOVERY_URL = "https://accounts.google.com/.well-known/openid-configuration"

GOOGLE_ISSUER = "https://accounts.google.com"

GOOGLE_JWKS_URL = "https://www.googleapis.com/oauth2/v3/certs"

GOOGLE_SIGNING_ALGORITHM = "RS256"

HTTP_TIMEOUT = 10.0


class GoogleDiscoveryError(Exception):
    """GoogleのDiscovery情報・公開鍵の取得に失敗した。"""


def _fetch_json(
    client: httpx2.Client,
    url: str,
) -> dict[str, Any]:
    try:
        response = client.get(url)
        response.raise_for_status()
        data = response.json()

    except (httpx2.HTTPError, ValueError):
        raise GoogleDiscoveryError("Googleの認証情報を取得できませんでした。") from None

    if not isinstance(data, dict):
        raise GoogleDiscoveryError("Googleの認証情報の形式が不正です。")

    return data


def _validate_discovery(
    discovery: dict[str, Any],
) -> str:
    if discovery.get("issuer") != GOOGLE_ISSUER:
        raise GoogleDiscoveryError("Google Discoveryのissuerが不正です。")

    jwks_uri = discovery.get("jwks_uri")

    if jwks_uri != GOOGLE_JWKS_URL:
        raise GoogleDiscoveryError("Google Discoveryのjwks_uriが不正です。")

    algorithms = discovery.get("id_token_signing_alg_values_supported")

    if not isinstance(algorithms, list) or GOOGLE_SIGNING_ALGORITHM not in algorithms:
        raise GoogleDiscoveryError("必要な署名アルゴリズムがサポートされていません。")

    return jwks_uri


def _validate_jwks(
    jwks: dict[str, Any],
) -> None:
    keys = jwks.get("keys")

    if not isinstance(keys, list) or not keys:
        raise GoogleDiscoveryError("Googleの公開鍵が存在しません。")

    if not all(isinstance(key, dict) and key for key in keys):
        raise GoogleDiscoveryError("Googleの公開鍵の形式が不正です。")


def fetch_google_signing_keys(
    *,
    transport: httpx2.BaseTransport | None = None,
) -> dict[str, Any]:
    """Googleの署名検証用公開鍵を取得する。"""

    with httpx2.Client(
        timeout=HTTP_TIMEOUT,
        follow_redirects=False,
        transport=transport,
    ) as client:
        discovery = _fetch_json(
            client,
            GOOGLE_DISCOVERY_URL,
        )

        jwks_uri = _validate_discovery(discovery)

        jwks = _fetch_json(
            client,
            jwks_uri,
        )

        _validate_jwks(jwks)

        return jwks
