from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Index,
    String,
    Uuid,
    column,
    func,
)
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql.functions import FunctionElement

from app.db.base import Base


class PostUpdateTimestamp(FunctionElement):
    type = DateTime(timezone=True)
    inherit_cache = True


@compiles(PostUpdateTimestamp, "postgresql")
def compile_post_update_timestamp_postgresql(
    element,
    compiler,
    **kwargs,
):
    current = compiler.process(
        element.clauses,
        **kwargs,
    )

    return f"GREATEST({current}, clock_timestamp())"


@compiles(PostUpdateTimestamp, "sqlite")
def compile_post_update_timestamp_sqlite(
    element,
    compiler,
    **kwargs,
):
    current = compiler.process(
        element.clauses,
        **kwargs,
    )

    return f"MAX({current}, CURRENT_TIMESTAMP)"


class Post(Base):
    __tablename__ = "posts"

    __table_args__ = (
        Index(
            "ix_posts_created_id",
            "created_at",
            "id",
        ),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid4,
    )

    author_user_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey(
            "users.id",
            name="fk_posts_author_user_id_users",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    hobby_label: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    content: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=PostUpdateTimestamp(
            column("updated_at"),
        ),
        nullable=False,
    )
