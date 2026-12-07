import json
from typing import Any

import pytest
from joserfc import jws, jwt
from joserfc.jwk import OctKey, RSAKey

from app.auth.google_discovery import GOOGLE_ISSUER
from app.auth.google_id_token import (
    GoogleIDTokenError,
    VerifiedGoogleIdentity,
    verify_google_id_token,
)

NOW = 1_800_000_000
CLIENT_ID = "hobbix-test-client"
NONCE = "a" * 43
KEY_ID = "test-key"

VALID_CLAIMS = {
    "iss": GOOGLE_ISSUER,
    "sub": "google-user-123",
    "aud": CLIENT_ID,
    "exp": NOW + 3600,
    "iat": NOW,
    "nonce": NONCE,
    "name": "Test User",
}


@pytest.fixture(scope="module")
def signing_key() -> RSAKey:
    return RSAKey.generate_key(2048)


@pytest.fixture(scope="module")
def other_signing_key() -> RSAKey:
    return RSAKey.generate_key(2048)


@pytest.fixture
def jwks(
    signing_key: RSAKey,
) -> dict[str, Any]:
    return {
        "keys": [
            {
                **signing_key.as_dict(private=False),
                "kid": KEY_ID,
                "alg": "RS256",
                "use": "sig",
            },
        ],
    }


def make_token(
    signing_key: RSAKey,
    claims: dict[str, Any] | None = None,
    header: dict[str, Any] | None = None,
) -> str:
    return jws.serialize_compact(
        header
        if header is not None
        else {
            "alg": "RS256",
            "kid": KEY_ID,
        },
        json.dumps(VALID_CLAIMS if claims is None else claims).encode("utf-8"),
        signing_key,
    )


def verify(
    token: str,
    jwks: dict[str, Any],
) -> VerifiedGoogleIdentity:
    return verify_google_id_token(
        token,
        client_id=CLIENT_ID,
        expected_nonce=NONCE,
        jwks=jwks,
        now=NOW,
    )


@pytest.mark.parametrize(
    "overrides",
    [
        {},
        {"iss": "accounts.google.com"},
        {"aud": [CLIENT_ID]},
        {"azp": CLIENT_ID},
        {"iat": NOW + 60},
    ],
)
def test_valid_id_token(
    signing_key: RSAKey,
    jwks: dict[str, Any],
    overrides: dict[str, Any],
) -> None:
    token = make_token(
        signing_key,
        {**VALID_CLAIMS, **overrides},
    )

    result = verify(token, jwks)

    assert result == VerifiedGoogleIdentity(
        issuer=GOOGLE_ISSUER,
        subject="google-user-123",
        display_name="Test User",
    )


@pytest.mark.parametrize(
    "missing_claim",
    ["iss", "sub", "aud", "exp", "iat", "nonce"],
)
def test_missing_required_claim(
    signing_key: RSAKey,
    jwks: dict[str, Any],
    missing_claim: str,
) -> None:
    claims = VALID_CLAIMS.copy()
    del claims[missing_claim]

    token = make_token(signing_key, claims)

    with pytest.raises(GoogleIDTokenError):
        verify(token, jwks)


@pytest.mark.parametrize(
    "overrides",
    [
        {"iss": "https://example.com"},
        {"sub": ""},
        {"sub": "a" * 256},
        {"sub": "日本語"},
        {"aud": "another-client"},
        {"aud": [CLIENT_ID, "another-client"]},
        {"aud": []},
        {"azp": "another-client"},
        {"azp": None},
        {"exp": NOW},
        {"exp": NOW - 1},
        {"exp": True},
        {"iat": NOW + 61},
        {"iat": str(NOW)},
        {"iat": NOW + 30, "exp": NOW + 10},
        {"nonce": "different-nonce"},
        {"nbf": NOW + 61},
        {"nbf": str(NOW)},
    ],
)
def test_invalid_claims_are_rejected(
    signing_key: RSAKey,
    jwks: dict[str, Any],
    overrides: dict[str, Any],
) -> None:
    token = make_token(
        signing_key,
        {**VALID_CLAIMS, **overrides},
    )

    with pytest.raises(GoogleIDTokenError):
        verify(token, jwks)


def test_invalid_signature(
    other_signing_key: RSAKey,
    jwks: dict[str, Any],
) -> None:
    token = make_token(other_signing_key)

    with pytest.raises(GoogleIDTokenError):
        verify(token, jwks)


@pytest.mark.parametrize(
    "header",
    [
        {"alg": "RS256"},
        {"alg": "RS256", "kid": "unknown-key"},
        {
            "alg": "RS256",
            "kid": KEY_ID,
            "jku": "https://example.com/keys",
        },
    ],
)
def test_invalid_header(
    signing_key: RSAKey,
    jwks: dict[str, Any],
    header: dict[str, Any],
) -> None:
    token = make_token(
        signing_key,
        header=header,
    )

    with pytest.raises(GoogleIDTokenError):
        verify(token, jwks)


def test_hs256_token_is_rejected(
    jwks: dict[str, Any],
) -> None:
    secret = OctKey.generate_key(256)

    token = jwt.encode(
        {"alg": "HS256", "kid": KEY_ID},
        VALID_CLAIMS,
        secret,
    )

    with pytest.raises(GoogleIDTokenError):
        verify(token, jwks)


def test_duplicate_key_id_is_rejected(
    signing_key: RSAKey,
    jwks: dict[str, Any],
) -> None:
    jwks["keys"].append(jwks["keys"][0].copy())

    token = make_token(signing_key)

    with pytest.raises(GoogleIDTokenError):
        verify(token, jwks)


@pytest.mark.parametrize(
    "overrides",
    [
        {"kty": "oct"},
        {"alg": "RS512"},
        {"use": "enc"},
        {"d": "private-key-data"},
    ],
)
def test_invalid_jwk_is_rejected(
    signing_key: RSAKey,
    jwks: dict[str, Any],
    overrides: dict[str, Any],
) -> None:
    jwks["keys"][0].update(overrides)

    token = make_token(signing_key)

    with pytest.raises(GoogleIDTokenError):
        verify(token, jwks)


@pytest.mark.parametrize(
    "token",
    [
        "",
        "not-a-jwt",
        "invalid.invalid.invalid",
    ],
)
def test_malformed_token(
    jwks: dict[str, Any],
    token: str,
) -> None:
    with pytest.raises(GoogleIDTokenError):
        verify(token, jwks)


def test_missing_display_name_is_allowed(
    signing_key: RSAKey,
    jwks: dict[str, Any],
) -> None:
    claims = VALID_CLAIMS.copy()
    del claims["name"]

    result = verify(
        make_token(signing_key, claims),
        jwks,
    )

    assert result.display_name is None


def test_nbf_boundary(
    signing_key: RSAKey,
    jwks: dict[str, Any],
) -> None:
    token = make_token(
        signing_key,
        {**VALID_CLAIMS, "nbf": NOW + 60},
    )

    result = verify(token, jwks)

    assert result.subject == "google-user-123"
