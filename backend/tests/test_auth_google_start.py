import base64
import hashlib
from datetime import UTC, datetime, timedelta
from urllib.parse import parse_qs, urlsplit

import pytest
from conftest import TestingSessionLocal
from pydantic import SecretStr
from sqlalchemy import func, select

from app.core.config import settings
from app.core.tokens import generate_token, hash_token
from app.models import ExternalIdentity, Invitation, OIDCFlow, User, UserSession
from app.services.invitation_service import create_invitation

START_URL = "/auth/google/start"


@pytest.fixture(autouse=True)
def configure_google(monkeypatch) -> None:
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


def csrf_headers() -> dict[str, str]:
    return {
        "Origin": settings.frontend_origin,
        "X-Hobbix-CSRF": "1",
    }


def count_flows() -> int:
    with TestingSessionLocal() as db:
        return db.scalar(select(func.count()).select_from(OIDCFlow)) or 0


def assert_failed_response(response, status_code: int) -> None:
    assert response.status_code == status_code
    assert "set-cookie" not in response.headers
    assert response.headers["cache-control"] == "no-store"
    assert count_flows() == 0


@pytest.mark.parametrize("with_invitation", [True, False])
def test_google_start_success(client, with_invitation) -> None:
    invitation_id = None
    body = {}

    if with_invitation:
        with TestingSessionLocal() as db, db.begin():
            invitation = create_invitation(db)
            invitation_id = invitation.invitation_id
            body["invitation_token"] = invitation.token

    response = client.post(
        START_URL,
        headers=csrf_headers(),
        json=body,
    )

    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["referrer-policy"] == "no-referrer"

    browser_token = response.cookies.get("hobbix_oidc_flow")
    assert browser_token is not None

    result = response.json()
    assert set(result) == {"authorization_url"}

    parsed_url = urlsplit(result["authorization_url"])
    parameters = parse_qs(parsed_url.query)

    assert parsed_url.scheme == "https"
    assert parsed_url.hostname == "accounts.google.com"
    assert parameters["response_type"] == ["code"]
    assert parameters["client_id"] == ["test-client-id"]
    assert parameters["redirect_uri"] == [settings.google_redirect_uri]
    assert parameters["code_challenge_method"] == ["S256"]

    assert set(parameters["scope"][0].split()) == {
        "openid",
        "profile",
        "email",
    }

    assert "client_secret" not in parameters
    assert "code_verifier" not in parameters
    assert browser_token not in result["authorization_url"]

    with TestingSessionLocal() as db:
        flow = db.scalars(select(OIDCFlow)).one()

        assert flow.browser_token_hash == hash_token(browser_token)
        assert flow.state_hash == hash_token(parameters["state"][0])
        assert flow.nonce == parameters["nonce"][0]
        assert flow.invitation_id == invitation_id

        expected_challenge = (
            base64.urlsafe_b64encode(
                hashlib.sha256(flow.code_verifier.encode()).digest()
            )
            .decode()
            .rstrip("=")
        )

        assert parameters["code_challenge"] == [expected_challenge]

        if invitation_id is not None:
            stored_invitation = db.get(Invitation, invitation_id)

            assert stored_invitation is not None
            assert stored_invitation.used_at is None
            assert stored_invitation.used_by is None

        for model in (User, ExternalIdentity, UserSession):
            assert db.scalar(select(func.count()).select_from(model)) == 0


@pytest.mark.parametrize(
    "token",
    [
        "",
        "invalid-token",
        generate_token(),
    ],
)
def test_google_start_rejects_invalid_invitation(
    client,
    token,
) -> None:
    response = client.post(
        START_URL,
        headers=csrf_headers(),
        json={"invitation_token": token},
    )

    assert_failed_response(response, 403)


@pytest.mark.parametrize(
    "invitation_status",
    ["expired", "used", "revoked"],
)
def test_google_start_rejects_unavailable_invitation(
    client,
    invitation_status,
) -> None:
    now = datetime.now(UTC)

    with TestingSessionLocal() as db, db.begin():
        issued = create_invitation(db)

        invitation = db.get(
            Invitation,
            issued.invitation_id,
        )

        assert invitation is not None

        if invitation_status == "expired":
            invitation.expires_at = now - timedelta(seconds=1)

        elif invitation_status == "used":
            invitation.used_at = now

        else:
            invitation.revoked_at = now

        token = issued.token

    response = client.post(
        START_URL,
        headers=csrf_headers(),
        json={"invitation_token": token},
    )

    assert_failed_response(response, 403)


@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"Origin": settings.frontend_origin},
        {
            "Origin": "https://attacker.example",
            "X-Hobbix-CSRF": "1",
        },
    ],
)
def test_google_start_requires_csrf(client, headers) -> None:
    response = client.post(
        START_URL,
        headers=headers,
        json={},
    )

    assert_failed_response(response, 403)


@pytest.mark.parametrize(
    "body",
    [
        {"invitation_token": ["sensitive-test-value"]},
        {"unexpected": "sensitive-test-value"},
    ],
)
def test_google_start_sanitizes_validation_error(
    client,
    body,
) -> None:
    response = client.post(
        START_URL,
        headers=csrf_headers(),
        json=body,
    )

    assert_failed_response(response, 422)
    assert "sensitive-test-value" not in response.text


def test_google_start_rolls_back_on_missing_configuration(
    client,
    monkeypatch,
) -> None:
    monkeypatch.setattr(settings, "google_client_id", None)

    response = client.post(
        START_URL,
        headers=csrf_headers(),
        json={},
    )

    assert_failed_response(response, 503)


def test_google_start_generates_independent_flows(
    client,
) -> None:
    first = client.post(
        START_URL,
        headers=csrf_headers(),
        json={},
    )

    second = client.post(
        START_URL,
        headers=csrf_headers(),
        json={},
    )

    assert first.status_code == 200
    assert second.status_code == 200

    first_token = first.cookies.get("hobbix_oidc_flow")
    second_token = second.cookies.get("hobbix_oidc_flow")

    assert first_token is not None
    assert second_token is not None
    assert first_token != second_token

    with TestingSessionLocal() as db:
        flows = list(db.scalars(select(OIDCFlow)))

        assert len(flows) == 2
        assert len({flow.state_hash for flow in flows}) == 2
        assert len({flow.browser_token_hash for flow in flows}) == 2
