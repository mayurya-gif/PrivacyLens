"""Add model versioning columns to risk_scores

Revision ID: 008
Revises: 007
Create Date: 2026-06-22
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "008"
down_revision: Union[str, None] = "007"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "risk_scores",
        sa.Column("model_version", sa.Text(), server_default="v1.0", nullable=True),
    )
    op.add_column(
        "risk_scores",
        sa.Column("computed_grade", sa.Text(), nullable=True),
    )
    op.add_column(
        "risk_scores",
        sa.Column("override_reason", sa.Text(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("risk_scores", "override_reason")
    op.drop_column("risk_scores", "computed_grade")
    op.drop_column("risk_scores", "model_version")
