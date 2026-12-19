"""occurrence dataset key

Adds `occurrence.dataset_key` (the GBIF dataset UUID) so the attributions panel can group GBIF credits by
dataset. Existing GBIF rows are backfilled from their stored attribution, which ends in
"dataset <uuid>)" unless it was cut at 200 characters; those rows get the key on the next daily run.

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-18 21:35:54.489868
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

UUID_LIKE = "________-____-____-____-____________"


def upgrade() -> None:
    with op.batch_alter_table("occurrence", schema=None) as batch_op:
        batch_op.add_column(sa.Column("dataset_key", sa.String(length=40), nullable=True))
        batch_op.create_index(batch_op.f("ix_occurrence_dataset_key"), ["dataset_key"], unique=False)

    op.execute(
        "UPDATE occurrence SET dataset_key = lower(substr(attribution, -37, 36)) "
        f"WHERE source = 'GBIF' AND is_demo = 0 AND attribution LIKE '%, dataset {UUID_LIKE})'"
    )


def downgrade() -> None:
    with op.batch_alter_table("occurrence", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_occurrence_dataset_key"))
        batch_op.drop_column("dataset_key")
