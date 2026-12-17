"""imagery_asset: kind, period, search window, licence, attribution

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-16 03:06:53.500771
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

UNIQUE = "uq_imagery_asset_record_kind_period"


def upgrade() -> None:
    with op.batch_alter_table("imagery_asset", schema=None) as batch_op:
        # server_default only so the NOT NULL columns can be added if rows already exist
        batch_op.add_column(
            sa.Column("kind", sa.String(length=20), nullable=False, server_default="truecolor")
        )
        batch_op.add_column(sa.Column("period", sa.String(length=10), nullable=False, server_default="after"))
        batch_op.add_column(sa.Column("window_from", sa.Date(), nullable=True))
        batch_op.add_column(sa.Column("window_to", sa.Date(), nullable=True))
        batch_op.add_column(sa.Column("licence", sa.String(length=80), nullable=True))
        batch_op.add_column(sa.Column("attribution", sa.String(length=200), nullable=True))
        batch_op.create_unique_constraint(UNIQUE, ["record_id", "kind", "period"])


def downgrade() -> None:
    with op.batch_alter_table("imagery_asset", schema=None) as batch_op:
        batch_op.drop_constraint(UNIQUE, type_="unique")
        batch_op.drop_column("attribution")
        batch_op.drop_column("licence")
        batch_op.drop_column("window_to")
        batch_op.drop_column("window_from")
        batch_op.drop_column("period")
        batch_op.drop_column("kind")
