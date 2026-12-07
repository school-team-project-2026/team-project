from pathlib import Path
from typing import Self
from urllib.parse import urlsplit

from pydantic import SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.core.auth_paths import GOOGLE_CALLBACK_PATH

ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    postgres_db: str
    postgres_user: str
    postgres_password: str
    postgres_host: str
    postgres_port: int = 5432

    gemini_api_key: SecretStr | None = None
    gemini_model: str = "gemini-3.8-flash"

    groq_api_key: SecretStr | None = None
    groq_model: str = "openai/gpt-oss-120b"

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
    )

    embedding_model: str = "intfloat/multilingual-e5-small"

    google_client_id: str | None = None
    google_client_secret: SecretStr | None = None

    google_redirect_uri: str = f"http://localhost:8000{GOOGLE_CALLBACK_PATH}"

    frontend_origin: str = "http://localhost:3000"

    auth_cookie_secure: bool = True

    @model_validator(mode="after")
    def validate_auth_configuration(self) -> Self:
        frontend = urlsplit(self.frontend_origin)
        callback = urlsplit(self.google_redirect_uri)
        validate_google_callback_url(
            self.google_redirect_uri,
        )

        if (
            frontend.scheme not in {"http", "https"}
            or not frontend.hostname
            or frontend.username is not None
            or frontend.password is not None
            or self.frontend_origin != f"{frontend.scheme}://{frontend.netloc}"
            or "\\" in self.frontend_origin
            or any(char.isspace() for char in self.frontend_origin)
        ):
            raise ValueError("Invalid frontend origin.")

        loopback_hosts = {"localhost", "127.0.0.1", "::1"}

        for endpoint in (frontend, callback):
            if endpoint.scheme not in {"http", "https"}:
                raise ValueError("Invalid authentication URL.")

            if endpoint.scheme != "https" and endpoint.hostname not in loopback_hosts:
                raise ValueError("HTTPS is required outside localhost.")

        if not self.auth_cookie_secure:
            if (
                frontend.hostname not in loopback_hosts
                or callback.hostname != frontend.hostname
                or frontend.scheme != "http"
                or callback.scheme != "http"
            ):
                raise ValueError(
                    "Insecure authentication cookies are "
                    "allowed only for local HTTP development."
                )

        return self


def validate_google_callback_url(uri: str) -> None:
    """Google Callback URLの構造を検証する。"""

    if "\\" in uri or any(
        char.isspace() or ord(char) < 32 or ord(char) == 127 for char in uri
    ):
        raise ValueError(
            "Google redirect URI contains invalid characters.",
        )

    try:
        parsed = urlsplit(uri)
        port = parsed.port

    except ValueError:
        raise ValueError(
            "Invalid Google redirect URI.",
        ) from None

    if parsed.scheme not in {"http", "https"}:
        raise ValueError(
            "Google redirect URI must use HTTP or HTTPS.",
        )

    if not parsed.hostname:
        raise ValueError(
            "Google redirect URI must contain a hostname.",
        )

    if parsed.username is not None or parsed.password is not None:
        raise ValueError(
            "Google redirect URI must not contain user information.",
        )

    if parsed.netloc.endswith(":") or (port is not None and port == 0):
        raise ValueError(
            "Google redirect URI contains an invalid port.",
        )

    if "?" in uri or "#" in uri:
        raise ValueError(
            "Google redirect URI must not contain a query or fragment.",
        )

    if parsed.path != GOOGLE_CALLBACK_PATH:
        raise ValueError(
            "Google redirect URI path does not match the callback route.",
        )


settings = Settings()
