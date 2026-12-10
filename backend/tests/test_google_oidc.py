import base64
import hashlib
from datetime import UTC, datetime, timedelta
from urllib.parse import parse_qs, urlparse
from uuid import uuid4

import httpx2
import pytest
from authlib.integrations.httpx_client import OAuth2Client
from pydantic import SecretStr

from app.auth import google_oidc
from app.core.config import settings
from app.core.tokens import generate_token
from app.services.oidc_flow_service import (
    ConsumedOIDCFlow,
    CreatedOIDCFlow,
)

TEST_CLIENT_ID = "test-client-id.apps.googleusercontent.com"
TEST_CLIENT_SECRET = "test-client-secret"
TEST_REDIRECT_URI = "http://localhost:8000/auth/google/callback"


@pytest.fixture
def configured_google(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        settings,
        "google_client_id",
        TEST_CLIENT_ID,
    )

    monkeypatch.setattr(
        settings,
        "google_client_secret",
        SecretStr(TEST_CLIENT_SECRET),
    )

    monkeypatch.setattr(
        settings,
        "google_redirect_uri",
        TEST_REDIRECT_URI,
    )


@pytest.fixture
def flow() -> CreatedOIDCFlow:
    return CreatedOIDCFlow(
        flow_id=uuid4(),
        state=generate_token(),
        nonce=generate_token(),
        code_verifier=generate_token(),
        expires_at=(datetime.now(UTC) + timedelta(minutes=10)),
    )


def test_build_authorization_url(
    configured_google: None,
    flow: CreatedOIDCFlow,
) -> None:
    url = google_oidc.build_authorization_url(
        flow,
    )

    parsed = urlparse(url)
    params = parse_qs(parsed.query)

    assert parsed.scheme == "https"
    assert parsed.netloc == "accounts.google.com"
    assert parsed.path == "/o/oauth2/v2/auth"

    assert params["client_id"] == [TEST_CLIENT_ID]

    assert params["redirect_uri"] == [TEST_REDIRECT_URI]

    assert params["response_type"] == ["code"]

    assert set(params["scope"][0].split()) == {
        "openid",
        "profile",
        "email",
    }

    assert params["state"] == [flow.state]
    assert params["nonce"] == [flow.nonce]

    assert params["code_challenge_method"] == ["S256"]

    assert "code_challenge" in params


def test_authorization_url_uses_correct_pkce(
    configured_google: None,
    flow: CreatedOIDCFlow,
) -> None:
    url = google_oidc.build_authorization_url(
        flow,
    )

    params = parse_qs(urlparse(url).query)

    digest = hashlib.sha256(flow.code_verifier.encode("ascii")).digest()

    expected_challenge = base64.urlsafe_b64encode(digest).decode("ascii").rstrip("=")

    assert params["code_challenge"] == [expected_challenge]


def test_authorization_url_does_not_expose_secrets(
    configured_google: None,
    flow: CreatedOIDCFlow,
) -> None:
    url = google_oidc.build_authorization_url(
        flow,
    )

    params = parse_qs(urlparse(url).query)

    assert "client_secret" not in params
    assert "code_verifier" not in params
    assert "invitation_token" not in params

    assert TEST_CLIENT_SECRET not in url
    assert flow.code_verifier not in url


@pytest.mark.parametrize(
    "missing_setting",
    [
        "google_client_id",
        "google_client_secret",
    ],
)
def test_missing_google_configuration(
    configured_google: None,
    flow: CreatedOIDCFlow,
    monkeypatch: pytest.MonkeyPatch,
    missing_setting: str,
) -> None:
    monkeypatch.setattr(
        settings,
        missing_setting,
        None,
    )

    with pytest.raises(google_oidc.GoogleOIDCConfigurationError):
        google_oidc.build_authorization_url(
            flow,
        )


@pytest.fixture
def consumed_flow() -> ConsumedOIDCFlow:
    return ConsumedOIDCFlow(
        nonce=generate_token(),
        code_verifier=generate_token(),
        invitation_id=None,
    )


def mock_google_transport(
    monkeypatch: pytest.MonkeyPatch,
    handler,
) -> None:
    transport = httpx2.MockTransport(handler)

    def build_client(**kwargs):
        return OAuth2Client(
            transport=transport,
            **kwargs,
        )

    monkeypatch.setattr(
        google_oidc,
        "OAuth2Client",
        build_client,
    )


def test_exchange_authorization_code(
    configured_google: None,
    consumed_flow: ConsumedOIDCFlow,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def handler(
        request: httpx2.Request,
    ) -> httpx2.Response:
        assert request.method == "POST"

        assert str(request.url) == ("https://oauth2.googleapis.com/token")

        params = parse_qs(request.content.decode("utf-8"))

        assert params["grant_type"] == ["authorization_code"]

        assert params["code"] == ["test-authorization-code"]

        assert params["code_verifier"] == [consumed_flow.code_verifier]

        assert params["client_id"] == [TEST_CLIENT_ID]

        assert params["client_secret"] == [TEST_CLIENT_SECRET]

        assert params["redirect_uri"] == [TEST_REDIRECT_URI]

        return httpx2.Response(
            200,
            json={
                "access_token": "fake-access-token",
                "refresh_token": "fake-refresh-token",
                "id_token": "fake-id-token",
                "token_type": "Bearer",
                "expires_in": 3600,
            },
        )

    mock_google_transport(
        monkeypatch,
        handler,
    )

    result = google_oidc.exchange_authorization_code(
        "test-authorization-code",
        consumed_flow,
    )

    assert result.id_token == "fake-id-token"

    assert not hasattr(result, "access_token")
    assert not hasattr(result, "refresh_token")

    assert "fake-id-token" not in repr(result)


@pytest.mark.parametrize(
    "id_token",
    [
        None,
        "",
        123,
    ],
)
def test_invalid_id_token_response(
    configured_google: None,
    consumed_flow: ConsumedOIDCFlow,
    monkeypatch: pytest.MonkeyPatch,
    id_token,
) -> None:
    def handler(request):
        return httpx2.Response(
            200,
            json={
                "access_token": "fake-access-token",
                "token_type": "Bearer",
                "id_token": id_token,
            },
        )

    mock_google_transport(
        monkeypatch,
        handler,
    )

    with pytest.raises(google_oidc.GoogleTokenExchangeError):
        google_oidc.exchange_authorization_code(
            "test-code",
            consumed_flow,
        )


def test_google_rejects_authorization_code(
    configured_google: None,
    consumed_flow: ConsumedOIDCFlow,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def handler(request):
        return httpx2.Response(
            400,
            json={
                "error": "invalid_grant",
                "error_description": "Invalid code",
            },
        )

    mock_google_transport(
        monkeypatch,
        handler,
    )

    with pytest.raises(google_oidc.GoogleTokenExchangeError):
        google_oidc.exchange_authorization_code(
            "test-code",
            consumed_flow,
        )


def test_google_token_exchange_timeout(
    configured_google: None,
    consumed_flow: ConsumedOIDCFlow,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def handler(request):
        raise httpx2.ReadTimeout(
            "Test timeout",
            request=request,
        )

    mock_google_transport(
        monkeypatch,
        handler,
    )

    with pytest.raises(google_oidc.GoogleTokenExchangeError):
        google_oidc.exchange_authorization_code(
            "test-code",
            consumed_flow,
        )


@pytest.mark.parametrize(
    "body",
    [
        "<html>Service unavailable</html>",
        "[]",
    ],
)
def test_malformed_token_response(
    configured_google: None,
    consumed_flow: ConsumedOIDCFlow,
    monkeypatch: pytest.MonkeyPatch,
    body: str,
) -> None:
    def handler(request):
        return httpx2.Response(
            200,
            text=body,
        )

    mock_google_transport(
        monkeypatch,
        handler,
    )

    with pytest.raises(google_oidc.GoogleTokenExchangeError):
        google_oidc.exchange_authorization_code(
            "test-code",
            consumed_flow,
        )


def test_empty_authorization_code_is_rejected(
    consumed_flow: ConsumedOIDCFlow,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def unexpected_call():
        pytest.fail("OAuth client must not be created.")

    monkeypatch.setattr(
        google_oidc,
        "_build_oauth_client",
        unexpected_call,
    )

    with pytest.raises(google_oidc.GoogleTokenExchangeError):
        google_oidc.exchange_authorization_code(
            "",
            consumed_flow,
        )
