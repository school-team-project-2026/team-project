import pytest
from pydantic import ValidationError

from app.core.auth_http import OIDC_FLOW_COOKIE_PATH
from app.core.auth_paths import GOOGLE_CALLBACK_PATH
from app.core.config import Settings
from app.main import app


def make_settings(
    redirect_uri: str,
    *,
    secure: bool = True,
) -> Settings:
    return Settings(
        _env_file=None,
        postgres_db="test_db",
        postgres_user="test_user",
        postgres_password="test_password",
        postgres_host="localhost",
        postgres_port=5432,
        google_client_id=None,
        google_client_secret=None,
        google_redirect_uri=redirect_uri,
        frontend_origin=(
            "https://hobbix.example" if secure else "http://localhost:3000"
        ),
        auth_cookie_secure=secure,
    )


@pytest.mark.parametrize(
    "redirect_uri",
    [
        "https:///auth/google/callback",
        "https://:443/auth/google/callback",
        "https://api.example.com/wrong/callback",
        "https://api.example.com/auth/google/callback/",
        "https://api.example.com/auth/google/callback?foo=bar",
        "https://api.example.com/auth/google/callback#fragment",
        "https://api.example.com:99999/auth/google/callback",
        "https://user:password@api.example.com/auth/google/callback",
        "https://api.example.com:/auth/google/callback",
    ],
    ids=[
        "missing-host",
        "empty-host-with-port",
        "wrong-path",
        "trailing-slash",
        "query",
        "fragment",
        "invalid-port",
        "userinfo",
        "empty-port",
    ],
)
def test_rejects_invalid_google_callback(
    redirect_uri: str,
) -> None:
    with pytest.raises(ValidationError):
        make_settings(redirect_uri)


def test_accepts_local_google_callback() -> None:
    redirect_uri = "http://localhost:8000/auth/google/callback"

    configured = make_settings(
        redirect_uri,
        secure=False,
    )

    assert configured.google_redirect_uri == redirect_uri
    assert configured.auth_cookie_secure is False


def test_accepts_https_google_callback() -> None:
    redirect_uri = "https://api.hobbix.example/auth/google/callback"

    configured = make_settings(redirect_uri)

    assert configured.google_redirect_uri == redirect_uri
    assert configured.auth_cookie_secure is True


def test_google_callback_path_consistency() -> None:
    paths = app.openapi()["paths"]

    assert GOOGLE_CALLBACK_PATH in paths
    assert "get" in paths[GOOGLE_CALLBACK_PATH]

    assert OIDC_FLOW_COOKIE_PATH == GOOGLE_CALLBACK_PATH
