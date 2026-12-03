"""add invitation usage check constraint

Revision ID: 8c1c5b03cebb
Revises: 9278d35f93ca
Create Date: 2026-12-02 09:49:32.265230

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "8c1c5b03cebb"
down_revision: str | Sequence[str] | None = "9278d35f93ca"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_check_constraint(
        "ck_invitations_used_by_requires_used_at",
        "invitations",
        "used_by IS NULL OR used_at IS NOT NULL",
    )


def downgrade() -> None:
    op.drop_constraint(
        "ck_invitations_used_by_requires_used_at",
        "invitations",
        type_="check",
    )
