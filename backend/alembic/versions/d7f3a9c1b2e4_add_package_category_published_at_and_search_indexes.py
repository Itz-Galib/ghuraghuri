"""add package category and published_at with public search indexes

Revision ID: d7f3a9c1b2e4
Revises: 4ef61e0b76ea
Create Date: 2026-11-27 13:15:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "d7f3a9c1b2e4"
down_revision: str | None = "4ef61e0b76ea"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "packages",
        sa.Column(
            "category",
            sa.String(length=80),
            nullable=True,
            server_default="TOUR",
        ),
    )
    op.add_column("packages", sa.Column("published_at", sa.DateTime(timezone=True), nullable=True))
    op.execute(
        """
        UPDATE packages
        SET category = 'TOUR'
        WHERE category IS NULL
        """
    )
    op.execute(
        """
        UPDATE packages
        SET published_at = COALESCE(updated_at, created_at)
        WHERE status = 'PUBLISHED' AND published_at IS NULL
        """
    )
    op.create_index(
        "ix_packages_public_destination", "packages", ["agency_id", "status", "destination"]
    )
    op.create_index(
        "ix_packages_public_category", "packages", ["agency_id", "status", "category"]
    )
    op.create_index(
        "ix_packages_public_published", "packages", ["agency_id", "status", "published_at"]
    )
    op.create_index(
        "ix_packages_public_final_price",
        "packages",
        ["agency_id", "status", sa.text("(base_price - discount)")],
    )


def downgrade() -> None:
    op.drop_index("ix_packages_public_final_price", table_name="packages")
    op.drop_index("ix_packages_public_published", table_name="packages")
    op.drop_index("ix_packages_public_category", table_name="packages")
    op.drop_index("ix_packages_public_destination", table_name="packages")
    op.drop_column("packages", "published_at")
    op.drop_column("packages", "category")
