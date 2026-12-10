from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import DateTime, ForeignKey, String, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class OIDCFlow(Base):
    __tablename__ = "oidc_flows"

    id: Mapped[UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid4,
    )

    provider: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
    )

    state_hash: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        unique=True,
    )

    browser_token_hash: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
    )

    nonce: Mapped[str] = mapped_column(
        String(43),
        nullable=False,
    )

    code_verifier: Mapped[str] = mapped_column(
        String(128),
        nullable=False,
    )

    invitation_id: Mapped[UUID | None] = mapped_column(
        Uuid,
        ForeignKey("invitations.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
