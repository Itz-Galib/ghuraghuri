"""add enquiry preferred_date

Revision ID: e6f0a1b2c3d4
Revises: d7f3a9c1b2e4
Create Date: 2026-11-27 13:40:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "e6f0a1b2c3d4"
down_revision: str | None = "d7f3a9c1b2e4"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "enquiries",
        sa.Column("preferred_date", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("enquiries", "preferred_date")
