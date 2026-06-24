"""Add vagueness_scores table

Revision ID: 007
Revises: 006
Create Date: 2026-06-22
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "007"
down_revision: Union[str, None] = "006"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "vagueness_scores",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("bundle_id", sa.Text(), nullable=False),
        sa.Column("overall_score", sa.Float(), nullable=False),
        sa.Column("grade", sa.Text(), nullable=False),
        sa.Column("grade_letter", sa.Text(), nullable=False),
        sa.Column("modality_density", sa.Float(), nullable=True),
        sa.Column("condition_density", sa.Float(), nullable=True),
        sa.Column("generalization_density", sa.Float(), nullable=True),
        sa.Column("quantifier_density", sa.Float(), nullable=True),
        sa.Column("reassurance_count", sa.Integer(), nullable=True),
        sa.Column("specificity_score", sa.Float(), nullable=True),
        sa.Column("flesch_kincaid_grade", sa.Float(), nullable=True),
        sa.Column("word_count", sa.Integer(), nullable=True),
        sa.Column("sentence_count", sa.Integer(), nullable=True),
        sa.Column("flagged_sentences", JSONB(), nullable=True),
        sa.Column(
            "computed_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["bundle_id"], ["app_profiles.bundle_id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("bundle_id", name="uq_vagueness_bundle_id"),
    )


def downgrade() -> None:
    op.drop_table("vagueness_scores")
