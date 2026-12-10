import time
from dataclasses import dataclass, field
from typing import Any

from joserfc import jwt
from joserfc.errors import JoseError
from joserfc.jwk import GuestProtocol, RSAKey

from app.auth.google_discovery import (
    GOOGLE_ISSUER,
    GOOGLE_SIGNING_ALGORITHM,
)

VALID_GOOGLE_ISSUERS = (
    GOOGLE_ISSUER,
    "accounts.google.com",
)

CLOCK_SKEW_SECONDS = 60
MAX_ID_TOKEN_LENGTH = 16384
MIN_RSA_KEY_SIZE = 2048

FORBIDDEN_HEADERS = {
    "jku",
    "jwk",
    "x5u",
    "x5c",
    "crit",
    "b64",
}

RSA_PRIVATE_FIELDS = {
    "d",
    "p",
    "q",
    "dp",
    "dq",
    "qi",
    "oth",
}


class GoogleIDTokenError(Exception):
    """Google ID Tokenの検証に失敗した。"""


@dataclass(frozen=True)
class VerifiedGoogleIdentity:
    issuer: str
    subject: str = field(repr=False)
    display_name: str | None = field(
        default=None,
        repr=False,
    )


def _select_signing_key(
    header: dict[str, Any],
    jwks: dict[str, Any],
) -> RSAKey:
    if header.get("alg") != GOOGLE_SIGNING_ALGORITHM:
        raise GoogleIDTokenError("署名アルゴリズムが不正です。")

    if FORBIDDEN_HEADERS.intersection(header):
        raise GoogleIDTokenError("許可されていないJWT Headerです。")

    kid = header.get("kid")

    if not isinstance(kid, str) or not kid:
        raise GoogleIDTokenError("公開鍵の識別子が不正です。")

    keys = jwks.get("keys")

    if not isinstance(keys, list):
        raise GoogleIDTokenError("公開鍵セットが不正です。")

    matched_keys = [
        key for key in keys if isinstance(key, dict) and key.get("kid") == kid
    ]

    if len(matched_keys) != 1:
        raise GoogleIDTokenError("署名検証用の公開鍵を特定できません。")

    key_data = matched_keys[0]

    if key_data.get("kty") != "RSA":
        raise GoogleIDTokenError("公開鍵の種類が不正です。")

    if key_data.get("alg", "RS256") != "RS256":
        raise GoogleIDTokenError("公開鍵のアルゴリズムが不正です。")

    if key_data.get("use", "sig") != "sig":
        raise GoogleIDTokenError("公開鍵の用途が不正です。")

    if RSA_PRIVATE_FIELDS.intersection(key_data):
        raise GoogleIDTokenError("公開鍵に秘密鍵情報が含まれています。")

    key = RSAKey.import_key(key_data)

    if key.raw_value.key_size < MIN_RSA_KEY_SIZE:
        raise GoogleIDTokenError("RSA鍵の長さが不足しています。")

    return key


def _validate_claims(
    claims: dict[str, Any],
    *,
    client_id: str,
    expected_nonce: str,
    now: int,
) -> VerifiedGoogleIdentity:
    issuer = claims.get("iss")

    if issuer not in VALID_GOOGLE_ISSUERS:
        raise GoogleIDTokenError("ID Tokenの発行者が不正です。")

    audience = claims.get("aud")

    if audience != client_id and audience != [client_id]:
        raise GoogleIDTokenError("ID Tokenの対象クライアントが不正です。")

    if "azp" in claims and claims["azp"] != client_id:
        raise GoogleIDTokenError("ID Tokenのazpが不正です。")

    expires_at = claims.get("exp")
    issued_at = claims.get("iat")

    if type(expires_at) is not int or expires_at <= now:
        raise GoogleIDTokenError("ID Tokenの有効期限が不正です。")

    if (
        type(issued_at) is not int
        or issued_at < 0
        or issued_at > now + CLOCK_SKEW_SECONDS
        or issued_at >= expires_at
    ):
        raise GoogleIDTokenError("ID Tokenの発行時刻が不正です。")

    if "nbf" in claims:
        not_before = claims["nbf"]

        if (
            type(not_before) is not int
            or not_before < 0
            or not_before > now + CLOCK_SKEW_SECONDS
            or not_before >= expires_at
        ):
            raise GoogleIDTokenError("ID Tokenの利用可能時刻が不正です。")

    if claims.get("nonce") != expected_nonce:
        raise GoogleIDTokenError("ID Tokenのnonceが一致しません。")

    subject = claims.get("sub")

    if (
        not isinstance(subject, str)
        or not subject
        or len(subject) > 255
        or not subject.isascii()
        or not subject.isprintable()
        or any(char.isspace() for char in subject)
    ):
        raise GoogleIDTokenError("Googleユーザーの識別子が不正です。")

    name = claims.get("name")

    display_name = name.strip() if isinstance(name, str) and name.strip() else None

    return VerifiedGoogleIdentity(
        issuer=GOOGLE_ISSUER,
        subject=subject,
        display_name=display_name,
    )


def verify_google_id_token(
    id_token: str,
    *,
    client_id: str,
    expected_nonce: str,
    jwks: dict[str, Any],
    now: int | None = None,
) -> VerifiedGoogleIdentity:
    """署名とClaimsを検証し、信頼できるユーザー情報を返す。"""

    if not client_id or not expected_nonce:
        raise GoogleIDTokenError("ID Tokenの検証条件が不足しています。")

    if not id_token or len(id_token) > MAX_ID_TOKEN_LENGTH or id_token.count(".") != 2:
        raise GoogleIDTokenError("ID Tokenの形式が不正です。")

    def resolve_key(guest: GuestProtocol) -> RSAKey:
        return _select_signing_key(
            guest.headers(),
            jwks,
        )

    try:
        decoded = jwt.decode(
            id_token,
            resolve_key,
            algorithms=[GOOGLE_SIGNING_ALGORITHM],
        )

    except (JoseError, ValueError, TypeError, KeyError, OverflowError):
        raise GoogleIDTokenError("ID Tokenの署名検証に失敗しました。") from None

    current_time = int(time.time()) if now is None else now

    return _validate_claims(
        decoded.claims,
        client_id=client_id,
        expected_nonce=expected_nonce,
        now=current_time,
    )
