from datetime import UTC, datetime, timedelta
from http.cookies import SimpleCookie
from unittest.mock import Mock
from urllib.parse import parse_qs, urlsplit

import pytest
from conftest import TestingSessionLocal
from pydantic import SecretStr
from sqlalchemy import func, select

from app.auth.google_discovery import (
    GOOGLE_ISSUER,
    GoogleDiscoveryError,
)
from app.auth.google_id_token import (
    GoogleIDTokenError,
    VerifiedGoogleIdentity,
)
from app.auth.google_oidc import (
    GoogleTokenExchangeError,
    UnverifiedGoogleToken,
)
from app.core.config import settings
from app.core.tokens import generate_token, hash_token
from app.models import (
    ExternalIdentity,
    Invitation,
    OIDCFlow,
    User,
    UserSession,
)
from app.routers import auth
from app.services.authentication_service import GoogleIdentityConflictError
from app.services.invitation_service import create_invitation

START_URL = "/auth/google/start"
CALLBACK_URL = "/auth/google/callback"

GOOGLE_SUBJECT = "test-google-subject"
ID_TOKEN = "test-id-token"
AUTHORIZATION_CODE = "test-authorization-code"

SIGNING_KEYS = {"keys": []}


@pytest.fixture(autouse=True)
def fake_google(monkeypatch):
    monkeypatch.setattr(
        settings,
        "google_client_id",
        "test-client-id",
    )
    monkeypatch.setattr(
        settings,
        "google_client_secret",
        SecretStr("test-client-secret"),
    )
    monkeypatch.setattr(
        settings,
        "auth_cookie_secure",
        False,
    )

    exchange = Mock(
        return_value=UnverifiedGoogleToken(
            id_token=ID_TOKEN,
        )
    )

    fetch_keys = Mock(
        return_value=SIGNING_KEYS,
    )

    verify = Mock(
        return_value=VerifiedGoogleIdentity(
            issuer=GOOGLE_ISSUER,
            subject=GOOGLE_SUBJECT,
            display_name="Test User",
        )
    )

    monkeypatch.setattr(
        auth,
        "exchange_authorization_code",
        exchange,
    )
    monkeypatch.setattr(
        auth,
        "fetch_google_signing_keys",
        fetch_keys,
    )
    monkeypatch.setattr(
        auth,
        "verify_google_id_token",
        verify,
    )

    return {
        "exchange": exchange,
        "fetch_keys": fetch_keys,
        "verify": verify,
    }


def count_rows(model) -> int:
    with TestingSessionLocal() as db:
        return db.scalar(select(func.count()).select_from(model)) or 0


def prepare_flow(
    client,
    invitation_token=None,
) -> tuple[str, str, str]:
    body = {}

    if invitation_token is not None:
        body["invitation_token"] = invitation_token

    response = client.post(
        START_URL,
        headers={
            "Origin": settings.frontend_origin,
            "X-Hobbix-CSRF": "1",
        },
        json=body,
    )

    assert response.status_code == 200

    authorization_url = response.json()["authorization_url"]

    parameters = parse_qs(urlsplit(authorization_url).query)

    browser_token = response.cookies.get("hobbix_oidc_flow")
    assert browser_token is not None

    return (
        parameters["state"][0],
        browser_token,
        parameters["nonce"][0],
    )


def execute_callback(client, state: str):
    return client.get(
        CALLBACK_URL,
        params={
            "state": state,
            "code": AUTHORIZATION_CODE,
        },
        follow_redirects=False,
    )


def response_cookies(response) -> SimpleCookie:
    cookies = SimpleCookie()

    for header in response.headers.get_list("set-cookie"):
        cookies.load(header)

    return cookies


def assert_callback_result(
    response,
    result: str,
    *,
    clear_flow: bool,
) -> None:
    assert response.status_code == 303
    assert response.headers["location"] == f"{settings.frontend_origin}/?auth={result}"
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["referrer-policy"] == "no-referrer"

    cookies = response_cookies(response)

    if clear_flow:
        assert cookies["hobbix_oidc_flow"]["max-age"] == "0"
        assert cookies["hobbix_oidc_flow"]["path"] == CALLBACK_URL

    else:
        assert "hobbix_oidc_flow" not in cookies

    if result != "success":
        assert "hobbix_session" not in cookies


def create_existing_user(*, active: bool):
    with TestingSessionLocal() as db, db.begin():
        user = User(
            display_name="Existing User",
            is_active=active,
        )

        db.add(user)
        db.flush()

        identity = ExternalIdentity(
            user_id=user.id,
            issuer=GOOGLE_ISSUER,
            subject=GOOGLE_SUBJECT,
        )

        db.add(identity)

        return user.id


@pytest.mark.parametrize("new_user", [True, False])
def test_google_callback_success(
    client,
    fake_google,
    new_user,
) -> None:
    invitation_id = None
    existing_user_id = None

    if new_user:
        with TestingSessionLocal() as db, db.begin():
            invitation = create_invitation(db)

        invitation_id = invitation.invitation_id

        state, _, nonce = prepare_flow(
            client,
            invitation.token,
        )

    else:
        existing_user_id = create_existing_user(
            active=True,
        )

        state, _, nonce = prepare_flow(client)

    # 外部通信開始前にFlowの消費が確定していることを確認
    def exchange_after_flow_commit(code, flow):
        assert count_rows(OIDCFlow) == 0
        assert count_rows(UserSession) == 0

        return UnverifiedGoogleToken(
            id_token=ID_TOKEN,
        )

    fake_google["exchange"].side_effect = exchange_after_flow_commit

    response = execute_callback(client, state)

    assert_callback_result(
        response,
        "success",
        clear_flow=True,
    )

    fake_google["exchange"].assert_called_once()
    fake_google["fetch_keys"].assert_called_once()

    fake_google["verify"].assert_called_once_with(
        ID_TOKEN,
        client_id="test-client-id",
        expected_nonce=nonce,
        jwks=SIGNING_KEYS,
    )

    cookie = response_cookies(response)["hobbix_session"]

    assert cookie["httponly"]
    assert cookie["path"] == "/"
    assert cookie["samesite"].lower() == "lax"

    with TestingSessionLocal() as db:
        user = db.scalars(select(User)).one()
        identity = db.scalars(select(ExternalIdentity)).one()
        session = db.scalars(select(UserSession)).one()

        assert identity.user_id == user.id
        assert identity.subject == GOOGLE_SUBJECT
        assert identity.issuer == GOOGLE_ISSUER

        assert session.user_id == user.id
        assert session.token_hash == hash_token(cookie.value)

        if new_user:
            assert user.display_name == "Test User"

            invitation = db.get(
                Invitation,
                invitation_id,
            )

            assert invitation is not None
            assert invitation.used_at is not None
            assert invitation.used_by == user.id

        else:
            assert user.id == existing_user_id
            assert user.display_name == "Existing User"

    assert count_rows(OIDCFlow) == 0


@pytest.mark.parametrize(
    "case",
    [
        "missing_state",
        "wrong_state",
        "duplicate_state",
        "duplicate_code",
        "missing_code",
        "code_and_error",
    ],
)
def test_google_callback_rejects_invalid_parameters(
    client,
    fake_google,
    case,
) -> None:
    state, _, _ = prepare_flow(client)

    params = [
        ("state", state),
        ("code", AUTHORIZATION_CODE),
    ]

    if case == "missing_state":
        params = [("code", AUTHORIZATION_CODE)]

    elif case == "wrong_state":
        params[0] = ("state", generate_token())

    elif case == "duplicate_state":
        params.append(("state", state))

    elif case == "duplicate_code":
        params.append(("code", AUTHORIZATION_CODE))

    elif case == "missing_code":
        params = [("state", state)]

    elif case == "code_and_error":
        params.append(("error", "access_denied"))

    response = client.get(
        CALLBACK_URL,
        params=params,
        follow_redirects=False,
    )

    assert_callback_result(
        response,
        "invalid_flow",
        clear_flow=False,
    )

    fake_google["exchange"].assert_not_called()

    assert count_rows(OIDCFlow) == 1
    assert count_rows(UserSession) == 0


@pytest.mark.parametrize(
    "cookie_value",
    [None, "invalid-browser-token"],
)
def test_google_callback_requires_browser_cookie(
    client,
    fake_google,
    cookie_value,
) -> None:
    state, _, _ = prepare_flow(client)

    client.cookies.clear()

    headers = {}

    if cookie_value is not None:
        headers["Cookie"] = f"hobbix_oidc_flow={cookie_value}"

    response = client.get(
        CALLBACK_URL,
        params={
            "state": state,
            "code": AUTHORIZATION_CODE,
        },
        headers=headers,
        follow_redirects=False,
    )

    assert_callback_result(
        response,
        "invalid_flow",
        clear_flow=False,
    )

    fake_google["exchange"].assert_not_called()

    assert count_rows(OIDCFlow) == 1


def test_google_callback_rejects_expired_flow(
    client,
    fake_google,
) -> None:
    state, _, _ = prepare_flow(client)

    with TestingSessionLocal() as db, db.begin():
        flow = db.scalars(select(OIDCFlow)).one()

        flow.expires_at = datetime.now(UTC) - timedelta(seconds=1)

    response = execute_callback(client, state)

    assert_callback_result(
        response,
        "invalid_flow",
        clear_flow=False,
    )

    fake_google["exchange"].assert_not_called()

    assert count_rows(UserSession) == 0


@pytest.mark.parametrize(
    ("provider_error", "expected_result"),
    [
        ("access_denied", "cancelled"),
        ("server_error", "failed"),
    ],
)
def test_google_callback_handles_provider_error(
    client,
    fake_google,
    provider_error,
    expected_result,
) -> None:
    state, _, _ = prepare_flow(client)

    response = client.get(
        CALLBACK_URL,
        params={
            "state": state,
            "error": provider_error,
            "error_description": "sensitive-test-description",
        },
        follow_redirects=False,
    )

    assert_callback_result(
        response,
        expected_result,
        clear_flow=True,
    )

    assert "sensitive-test-description" not in (response.headers["location"])

    fake_google["exchange"].assert_not_called()

    assert count_rows(OIDCFlow) == 0
    assert count_rows(UserSession) == 0


@pytest.mark.parametrize(
    ("operation", "exception"),
    [
        (
            "exchange",
            GoogleTokenExchangeError("test failure"),
        ),
        (
            "fetch_keys",
            GoogleDiscoveryError("test failure"),
        ),
        (
            "verify",
            GoogleIDTokenError("test failure"),
        ),
    ],
)
def test_google_callback_handles_external_failure(
    client,
    fake_google,
    operation,
    exception,
) -> None:
    with TestingSessionLocal() as db, db.begin():
        invitation = create_invitation(db)

    state, _, _ = prepare_flow(
        client,
        invitation.token,
    )

    fake_google[operation].side_effect = exception

    response = execute_callback(client, state)

    assert_callback_result(
        response,
        "failed",
        clear_flow=True,
    )

    assert count_rows(OIDCFlow) == 0
    assert count_rows(User) == 0
    assert count_rows(ExternalIdentity) == 0
    assert count_rows(UserSession) == 0

    with TestingSessionLocal() as db:
        stored_invitation = db.get(
            Invitation,
            invitation.invitation_id,
        )

        assert stored_invitation is not None
        assert stored_invitation.used_at is None


def test_google_callback_rejects_new_user_without_invitation(
    client,
) -> None:
    state, _, _ = prepare_flow(client)

    response = execute_callback(client, state)

    assert_callback_result(
        response,
        "invitation_unavailable",
        clear_flow=True,
    )

    assert count_rows(OIDCFlow) == 0
    assert count_rows(User) == 0
    assert count_rows(ExternalIdentity) == 0
    assert count_rows(UserSession) == 0


def test_google_callback_rolls_back_revoked_invitation(
    client,
) -> None:
    with TestingSessionLocal() as db, db.begin():
        invitation = create_invitation(db)

    state, _, _ = prepare_flow(
        client,
        invitation.token,
    )

    with TestingSessionLocal() as db, db.begin():
        stored_invitation = db.get(
            Invitation,
            invitation.invitation_id,
        )

        assert stored_invitation is not None

        stored_invitation.revoked_at = datetime.now(UTC)

    response = execute_callback(client, state)

    assert_callback_result(
        response,
        "invitation_unavailable",
        clear_flow=True,
    )

    assert count_rows(OIDCFlow) == 0
    assert count_rows(User) == 0
    assert count_rows(ExternalIdentity) == 0
    assert count_rows(UserSession) == 0


def test_google_callback_rejects_inactive_user(
    client,
) -> None:
    create_existing_user(active=False)

    state, _, _ = prepare_flow(client)

    response = execute_callback(client, state)

    assert_callback_result(
        response,
        "account_unavailable",
        clear_flow=True,
    )

    assert count_rows(User) == 1
    assert count_rows(UserSession) == 0
    assert count_rows(OIDCFlow) == 0


def test_google_callback_handles_registration_conflict(
    client,
    monkeypatch,
) -> None:
    state, _, _ = prepare_flow(client)

    monkeypatch.setattr(
        auth,
        "authenticate_google_user",
        Mock(
            side_effect=GoogleIdentityConflictError(
                "test conflict",
            )
        ),
    )

    response = execute_callback(client, state)

    assert_callback_result(
        response,
        "conflict",
        clear_flow=True,
    )

    assert count_rows(OIDCFlow) == 0
    assert count_rows(UserSession) == 0


def test_google_callback_rejects_replay(
    client,
    fake_google,
) -> None:
    create_existing_user(active=True)

    state, browser_token, _ = prepare_flow(client)

    first = execute_callback(client, state)

    assert_callback_result(
        first,
        "success",
        clear_flow=True,
    )

    # 古いCookieとstateを意図的に再送する
    client.cookies.clear()

    second = client.get(
        CALLBACK_URL,
        params={
            "state": state,
            "code": AUTHORIZATION_CODE,
        },
        headers={
            "Cookie": f"hobbix_oidc_flow={browser_token}",
        },
        follow_redirects=False,
    )

    assert_callback_result(
        second,
        "invalid_flow",
        clear_flow=False,
    )

    fake_google["exchange"].assert_called_once()

    assert count_rows(User) == 1
    assert count_rows(UserSession) == 1
    assert count_rows(OIDCFlow) == 0
