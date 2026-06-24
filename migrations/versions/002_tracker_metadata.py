"""Add tracker entry metadata columns

Revision ID: 002
Revises: 001
Create Date: 2026-06-20
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "002"
down_revision: Union[str, None] = "001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("tracker_entries", sa.Column("network_signature", sa.Text(), nullable=True))
    op.add_column(
        "tracker_entries",
        sa.Column("domains", postgresql.ARRAY(sa.Text()), nullable=True),
    )
    op.add_column(
        "tracker_entries",
        sa.Column("aliases", postgresql.ARRAY(sa.Text()), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("tracker_entries", "aliases")
    op.drop_column("tracker_entries", "domains")
    op.drop_column("tracker_entries", "network_signature")
