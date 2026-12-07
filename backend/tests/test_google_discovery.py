from typing import Any

import httpx2
import pytest

from app.auth.google_discovery import (
    GOOGLE_DISCOVERY_URL,
    GOOGLE_ISSUER,
    GOOGLE_JWKS_URL,
    GoogleDiscoveryError,
    fetch_google_signing_keys,
)

VALID_DISCOVERY = {
    "issuer": GOOGLE_ISSUER,
    "jwks_uri": GOOGLE_JWKS_URL,
    "id_token_signing_alg_values_supported": ["RS256"],
}

VALID_JWKS = {
    "keys": [
        {
            "kid": "test-key",
            "kty": "RSA",
            "alg": "RS256",
            "use": "sig",
            "n": "test-modulus",
            "e": "AQAB",
        },
    ],
}


def test_fetch_google_signing_keys() -> None:
    requested_urls: list[str] = []

    def handler(
        request: httpx2.Request,
    ) -> httpx2.Response:
        url = str(request.url)

        requested_urls.append(url)

        assert request.method == "GET"

        if url == GOOGLE_DISCOVERY_URL:
            return httpx2.Response(
                200,
                json=VALID_DISCOVERY,
            )

        if url == GOOGLE_JWKS_URL:
            return httpx2.Response(
                200,
                json=VALID_JWKS,
            )

        pytest.fail(f"Unexpected URL: {url}")

    result = fetch_google_signing_keys(
        transport=httpx2.MockTransport(handler),
    )

    assert result == VALID_JWKS

    assert requested_urls == [
        GOOGLE_DISCOVERY_URL,
        GOOGLE_JWKS_URL,
    ]


@pytest.mark.parametrize(
    "discovery",
    [
        [],
        {},
        {
            **VALID_DISCOVERY,
            "issuer": "https://example.com",
        },
        {
            **VALID_DISCOVERY,
            "jwks_uri": "https://example.com/keys",
        },
        {
            **VALID_DISCOVERY,
            "jwks_uri": ("http://www.googleapis.com/oauth2/v3/certs"),
        },
        {
            **VALID_DISCOVERY,
            "id_token_signing_alg_values_supported": "RS256",
        },
        {
            **VALID_DISCOVERY,
            "id_token_signing_alg_values_supported": ["HS256"],
        },
    ],
)
def test_invalid_discovery_is_rejected(
    discovery: Any,
) -> None:
    def handler(
        request: httpx2.Request,
    ) -> httpx2.Response:
        assert str(request.url) == GOOGLE_DISCOVERY_URL

        return httpx2.Response(
            200,
            json=discovery,
        )

    with pytest.raises(GoogleDiscoveryError):
        fetch_google_signing_keys(
            transport=httpx2.MockTransport(handler),
        )


@pytest.mark.parametrize(
    "jwks",
    [
        [],
        {},
        {"keys": "invalid"},
        {"keys": []},
        {"keys": [None]},
        {"keys": [{}]},
    ],
)
def test_invalid_jwks_is_rejected(
    jwks: Any,
) -> None:
    def handler(
        request: httpx2.Request,
    ) -> httpx2.Response:
        url = str(request.url)

        if url == GOOGLE_DISCOVERY_URL:
            return httpx2.Response(
                200,
                json=VALID_DISCOVERY,
            )

        assert url == GOOGLE_JWKS_URL

        return httpx2.Response(
            200,
            json=jwks,
        )

    with pytest.raises(GoogleDiscoveryError):
        fetch_google_signing_keys(
            transport=httpx2.MockTransport(handler),
        )


@pytest.mark.parametrize(
    "failure_url",
    [
        GOOGLE_DISCOVERY_URL,
        GOOGLE_JWKS_URL,
    ],
)
@pytest.mark.parametrize(
    "failure_type",
    [
        "http_error",
        "timeout",
        "invalid_json",
        "redirect",
    ],
)
def test_fetch_failure_is_rejected(
    failure_url: str,
    failure_type: str,
) -> None:
    def handler(
        request: httpx2.Request,
    ) -> httpx2.Response:
        url = str(request.url)

        if url == failure_url:
            if failure_type == "http_error":
                return httpx2.Response(503)

            if failure_type == "timeout":
                raise httpx2.ReadTimeout(
                    "Request timed out",
                    request=request,
                )

            if failure_type == "invalid_json":
                return httpx2.Response(
                    200,
                    text="not json",
                )

            if failure_type == "redirect":
                return httpx2.Response(
                    302,
                    headers={
                        "Location": "https://example.com/keys",
                    },
                )

            pytest.fail("Unknown failure type")

        if url == GOOGLE_DISCOVERY_URL:
            return httpx2.Response(
                200,
                json=VALID_DISCOVERY,
            )

        pytest.fail(f"Unexpected URL: {url}")

    with pytest.raises(GoogleDiscoveryError):
        fetch_google_signing_keys(
            transport=httpx2.MockTransport(handler),
        )
