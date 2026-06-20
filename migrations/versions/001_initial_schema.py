"""Initial schema

Revision ID: 001
Revises:
Create Date: 2026-06-19
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "app_profiles",
        sa.Column("bundle_id", sa.Text(), nullable=False),
        sa.Column("app_name", sa.Text(), nullable=False),
        sa.Column("developer_name", sa.Text(), nullable=True),
        sa.Column("app_store_url", sa.Text(), nullable=True),
        sa.Column("icon_url", sa.Text(), nullable=True),
        sa.Column("category", sa.Text(), nullable=True),
        sa.Column("privacy_policy_url", sa.Text(), nullable=True),
        sa.Column("apple_id", sa.Text(), nullable=True),
        sa.Column("last_analyzed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("bundle_id"),
    )

    op.create_table(
        "tracker_entries",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("code_signature", sa.Text(), nullable=True),
        sa.Column("category", sa.Text(), nullable=True),
        sa.Column("risk_level", sa.Text(), nullable=True),
        sa.Column("source", sa.Text(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_tracker_entries_name", "tracker_entries", ["name"])

    op.create_table(
        "nutrition_labels",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("bundle_id", sa.Text(), nullable=False),
        sa.Column("data_types", postgresql.JSONB(), nullable=True),
        sa.Column("is_tracking", sa.Boolean(), nullable=True),
        sa.Column("tracking_domains", postgresql.ARRAY(sa.Text()), nullable=True),
        sa.Column("declared_sdks", postgresql.ARRAY(sa.Text()), nullable=True),
        sa.Column("fetched_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["bundle_id"], ["app_profiles.bundle_id"]),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "policy_signals",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("bundle_id", sa.Text(), nullable=False),
        sa.Column("sells_data", sa.Boolean(), nullable=True),
        sa.Column("named_third_parties", postgresql.ARRAY(sa.Text()), nullable=True),
        sa.Column("retention_period", sa.Text(), nullable=True),
        sa.Column("has_opt_out", sa.Boolean(), nullable=True),
        sa.Column("transfers_internationally", sa.Boolean(), nullable=True),
        sa.Column("red_flags", postgresql.ARRAY(sa.Text()), nullable=True),
        sa.Column("raw_policy_text", sa.Text(), nullable=True),
        sa.Column("analyzed_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["bundle_id"], ["app_profiles.bundle_id"]),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "sdk_matches",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("bundle_id", sa.Text(), nullable=False),
        sa.Column("sdk_name", sa.Text(), nullable=True),
        sa.Column("tracker_category", sa.Text(), nullable=True),
        sa.Column("risk_level", sa.Text(), nullable=True),
        sa.Column("data_shared_with", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["bundle_id"], ["app_profiles.bundle_id"]),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "risk_scores",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("bundle_id", sa.Text(), nullable=False),
        sa.Column("overall_grade", sa.CHAR(length=1), nullable=True),
        sa.Column("overall_score", sa.Float(), nullable=True),
        sa.Column("collection_score", sa.Float(), nullable=True),
        sa.Column("sharing_score", sa.Float(), nullable=True),
        sa.Column("consistency_score", sa.Float(), nullable=True),
        sa.Column("high_risk_sdks", sa.Integer(), nullable=True),
        sa.Column("sells_data", sa.Boolean(), nullable=True),
        sa.Column("computed_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["bundle_id"], ["app_profiles.bundle_id"]),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "discrepancies",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("bundle_id", sa.Text(), nullable=False),
        sa.Column("flag_type", sa.Text(), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("severity", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["bundle_id"], ["app_profiles.bundle_id"]),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("discrepancies")
    op.drop_table("risk_scores")
    op.drop_table("sdk_matches")
    op.drop_table("policy_signals")
    op.drop_table("nutrition_labels")
    op.drop_index("ix_tracker_entries_name", table_name="tracker_entries")
    op.drop_table("tracker_entries")
    op.drop_table("app_profiles")
