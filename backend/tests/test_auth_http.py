from datetime import UTC, datetime, timedelta
from http.cookies import SimpleCookie

import pytest
from fastapi import HTTPException, Request, Response
from fastapi.testclient import TestClient

from app.core import auth_http
from app.core.config import settings
from app.main import app

NOW = datetime(2026, 12, 7, 0, 0, tzinfo=UTC)


def make_request(
    headers: list[tuple[bytes, bytes]],
) -> Request:
    return Request(
        {
            "type": "http",
            "method": "POST",
            "path": "/auth/logout",
            "headers": headers,
        }
    )


def test_csrf_accepts_trusted_request() -> None:
    request = make_request(
        [
            (b"origin", settings.frontend_origin.encode()),
            (b"x-hobbix-csrf", b"1"),
        ]
    )

    auth_http.require_csrf(request)


@pytest.mark.parametrize(
    ("origin", "csrf_value"),
    [
        ("https://attacker.example", "1"),
        ("null", "1"),
        (None, "1"),
        ("trusted", None),
        ("trusted", ""),
        ("trusted", "0"),
        ("trusted", "invalid"),
    ],
)
def test_csrf_rejects_invalid_request(
    origin: str | None,
    csrf_value: str | None,
) -> None:
    headers = []

    if origin == "trusted":
        origin = settings.frontend_origin

    if origin is not None:
        headers.append((b"origin", origin.encode()))

    if csrf_value is not None:
        headers.append((b"x-hobbix-csrf", csrf_value.encode()))

    with pytest.raises(HTTPException) as exc:
        auth_http.require_csrf(make_request(headers))

    assert exc.value.status_code == 403


@pytest.mark.parametrize(
    "duplicate_header",
    [b"origin", b"x-hobbix-csrf"],
)
def test_csrf_rejects_duplicate_headers(
    duplicate_header: bytes,
) -> None:
    headers = [
        (b"origin", settings.frontend_origin.encode()),
        (b"x-hobbix-csrf", b"1"),
    ]

    headers.extend(
        (name, value) for name, value in list(headers) if name == duplicate_header
    )

    with pytest.raises(HTTPException) as exc:
        auth_http.require_csrf(make_request(headers))

    assert exc.value.status_code == 403


@pytest.mark.parametrize("secure", [True, False])
@pytest.mark.parametrize(
    ("setter", "name", "path", "ttl"),
    [
        (
            auth_http.set_session_cookie,
            "hobbix_session",
            "/",
            86400,
        ),
        (
            auth_http.set_oidc_flow_cookie,
            "hobbix_oidc_flow",
            "/auth/google/callback",
            300,
        ),
    ],
)
def test_auth_cookie_attributes(
    monkeypatch,
    secure,
    setter,
    name,
    path,
    ttl,
) -> None:
    monkeypatch.setattr(
        auth_http.settings,
        "auth_cookie_secure",
        secure,
    )
    monkeypatch.setattr(auth_http, "_utc_now", lambda: NOW)

    response = Response()

    setter(
        response,
        "test-token",
        NOW + timedelta(seconds=ttl),
    )

    cookies = SimpleCookie()
    cookies.load(response.headers["set-cookie"])

    cookie = cookies[name]

    assert cookie.value == "test-token"
    assert cookie["path"] == path
    assert cookie["max-age"] == str(ttl)
    assert cookie["samesite"].lower() == "lax"
    assert bool(cookie["httponly"])
    assert bool(cookie["secure"]) == secure
    assert not cookie["domain"]
    assert cookie["expires"]


@pytest.mark.parametrize(
    ("clearer", "name", "path"),
    [
        (
            auth_http.clear_session_cookie,
            "hobbix_session",
            "/",
        ),
        (
            auth_http.clear_oidc_flow_cookie,
            "hobbix_oidc_flow",
            "/auth/google/callback",
        ),
    ],
)
def test_clear_auth_cookie(clearer, name, path) -> None:
    response = Response()

    clearer(response)

    cookies = SimpleCookie()
    cookies.load(response.headers["set-cookie"])

    assert cookies[name]["max-age"] == "0"
    assert cookies[name]["path"] == path


def test_expired_cookie_has_zero_max_age(
    monkeypatch,
) -> None:
    monkeypatch.setattr(auth_http, "_utc_now", lambda: NOW)

    response = Response()

    auth_http.set_session_cookie(
        response,
        "test-token",
        NOW - timedelta(seconds=1),
    )

    cookies = SimpleCookie()
    cookies.load(response.headers["set-cookie"])

    assert cookies["hobbix_session"]["max-age"] == "0"


def test_cookie_rejects_naive_expiration() -> None:
    with pytest.raises(ValueError):
        auth_http.set_session_cookie(
            Response(),
            "test-token",
            NOW.replace(tzinfo=None),
        )


def test_auth_response_disables_caching() -> None:
    response = Response()

    auth_http.prevent_auth_caching(response)

    assert response.headers["cache-control"] == "no-store"
    assert response.headers["referrer-policy"] == "no-referrer"


def test_cors_accepts_auth_preflight() -> None:
    with TestClient(app) as client:
        response = client.options(
            "/auth/google/start",
            headers={
                "Origin": settings.frontend_origin,
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": ("content-type,x-hobbix-csrf"),
            },
        )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == settings.frontend_origin
    assert response.headers["access-control-allow-credentials"] == "true"


def test_cors_rejects_untrusted_origin() -> None:
    with TestClient(app) as client:
        response = client.options(
            "/auth/google/start",
            headers={
                "Origin": "https://attacker.example",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "x-hobbix-csrf",
            },
        )

    assert response.status_code == 400
    assert "access-control-allow-origin" not in response.headers
