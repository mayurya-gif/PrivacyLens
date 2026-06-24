"""add privacy_actions and privacy_progress tables

Revision ID: 012
Revises: 011
Create Date: 2026-06-22
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "012"
down_revision: Union[str, None] = "011"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "privacy_actions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("device_token", sa.Text(), nullable=False),
        sa.Column("action_type", sa.Text(), nullable=False),
        sa.Column("bundle_id", sa.Text(), nullable=True),
        sa.Column("description", sa.Text()),
        sa.Column("points_earned", sa.Integer(), server_default="10"),
        sa.Column(
            "completed_at",
            sa.TIMESTAMP(timezone=True),
            server_default=sa.func.now(),
        ),
    )
    op.create_table(
        "privacy_progress",
        sa.Column("device_token", sa.Text(), primary_key=True),
        sa.Column("total_score", sa.Integer(), server_default="0"),
        sa.Column("actions_completed", sa.Integer(), server_default="0"),
        sa.Column("current_streak_weeks", sa.Integer(), server_default="0"),
        sa.Column("last_action_week", sa.Text(), nullable=True),
        sa.Column("companies_removed", sa.Integer(), server_default="0"),
        sa.Column("permissions_revoked", sa.Integer(), server_default="0"),
        sa.Column("deletions_requested", sa.Integer(), server_default="0"),
        sa.Column(
            "updated_at",
            sa.TIMESTAMP(timezone=True),
            server_default=sa.func.now(),
        ),
    )


def downgrade() -> None:
    op.drop_table("privacy_progress")
    op.drop_table("privacy_actions")
