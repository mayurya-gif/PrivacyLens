"""Create risk_scores_archive table

Revision ID: 009
Revises: 008
Create Date: 2026-06-22
"""

from typing import Sequence, Union

from alembic import op

revision: str = "009"
down_revision: Union[str, None] = "008"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE IF NOT EXISTS risk_scores_archive (
            id              SERIAL PRIMARY KEY,
            bundle_id       TEXT NOT NULL,
            overall_grade   TEXT,
            overall_score   FLOAT,
            collection_score FLOAT,
            sharing_score   FLOAT,
            consistency_score FLOAT,
            high_risk_sdks  INT,
            sells_data      BOOLEAN,
            verdict         TEXT,
            model_version   TEXT NOT NULL DEFAULT 'v1.0',
            original_computed_at TIMESTAMPTZ,
            archived_at     TIMESTAMPTZ DEFAULT NOW()
        )
    """)


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS risk_scores_archive")
