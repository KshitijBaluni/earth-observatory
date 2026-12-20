"""gbif dataset titles

Adds `gbif_dataset` (dataset key → title) so the attributions panel can name each GBIF dataset instead of
showing its UUID. The GBIF adapter fills it from GBIF's dataset API, once per new key; nothing to backfill.

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-19 23:35:41.427911
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "gbif_dataset",
        sa.Column("key", sa.String(length=40), nullable=False),
        sa.Column("title", sa.String(length=300), nullable=False),
        sa.Column("fetched_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("key"),
    )


def downgrade() -> None:
    op.drop_table("gbif_dataset")
