from uuid import UUID

from pydantic import BaseModel, ConfigDict, SecretStr


class GoogleStartRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    invitation_token: SecretStr | None = None


class GoogleStartResponse(BaseModel):
    authorization_url: str


class AuthErrorResponse(BaseModel):
    detail: str


class CurrentUserResponse(BaseModel):
    id: UUID
    display_name: str
