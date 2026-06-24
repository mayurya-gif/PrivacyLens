"""add user_onboarding_state table

Revision ID: 011
Revises: 010
Create Date: 2026-06-22
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "011"
down_revision: Union[str, None] = "010"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "user_onboarding_state",
        sa.Column("device_token", sa.Text(), primary_key=True),
        sa.Column("breach_email_added", sa.Boolean(), server_default="false"),
        sa.Column("first_scan_completed", sa.Boolean(), server_default="false"),
        sa.Column("action_centre_visited", sa.Boolean(), server_default="false"),
        sa.Column("digest_opted_in", sa.Boolean(), server_default="true"),
        sa.Column("onboarding_completed_at", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.TIMESTAMP(timezone=True),
            server_default=sa.func.now(),
        ),
    )


def downgrade() -> None:
    op.drop_table("user_onboarding_state")
