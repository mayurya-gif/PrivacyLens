"""add correction_requests table

Revision ID: 010
Revises: 009
Create Date: 2026-06-19
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "010"
down_revision: Union[str, None] = "009"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "correction_requests",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("bundle_id", sa.Text(), nullable=False),
        sa.Column("app_name", sa.Text()),
        sa.Column("developer_email", sa.Text(), nullable=False),
        sa.Column("disputed_signal_key", sa.Text()),
        sa.Column("dispute_description", sa.Text(), nullable=False),
        sa.Column("evidence_url", sa.Text()),
        sa.Column("status", sa.Text(), server_default="pending"),
        sa.Column("reviewer_notes", sa.Text()),
        sa.Column("outcome_description", sa.Text()),
        sa.Column(
            "submitted_at",
            sa.TIMESTAMP(timezone=True),
            server_default=sa.func.now(),
        ),
        sa.Column("resolved_at", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column("sla_deadline", sa.TIMESTAMP(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_table("correction_requests")
