"""Add Vigil threat intelligence tables and risk score verdict fields

Revision ID: 003
Revises: 002
Create Date: 2026-06-20
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "003"
down_revision: Union[str, None] = "002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "threat_signals",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("signal_key", sa.Text(), nullable=False),
        sa.Column("tier", sa.Text(), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("source", sa.Text(), nullable=False),
        sa.Column("score_penalty", sa.Float(), server_default="0", nullable=False),
        sa.Column("arc", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("signal_key"),
    )

    op.create_table(
        "app_signals",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("bundle_id", sa.Text(), nullable=False),
        sa.Column("signal_key", sa.Text(), nullable=False),
        sa.Column("fired", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("evidence", sa.Text(), nullable=True),
        sa.Column("detected_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["bundle_id"], ["app_profiles.bundle_id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["signal_key"], ["threat_signals.signal_key"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("bundle_id", "signal_key"),
    )

    op.create_table(
        "policy_snapshots",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("bundle_id", sa.Text(), nullable=False),
        sa.Column("policy_hash", sa.Text(), nullable=False),
        sa.Column("policy_text", sa.Text(), nullable=False),
        sa.Column("signals_snapshot", postgresql.JSONB(), nullable=True),
        sa.Column("grade_snapshot", sa.CHAR(length=1), nullable=True),
        sa.Column("captured_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["bundle_id"], ["app_profiles.bundle_id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "policy_changes",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("bundle_id", sa.Text(), nullable=False),
        sa.Column("change_type", sa.Text(), nullable=False),
        sa.Column("severity", sa.Text(), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("old_value", sa.Text(), nullable=True),
        sa.Column("new_value", sa.Text(), nullable=True),
        sa.Column("detected_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["bundle_id"], ["app_profiles.bundle_id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "category_rankings",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("bundle_id", sa.Text(), nullable=False),
        sa.Column("category", sa.Text(), nullable=False),
        sa.Column("rank_in_category", sa.Integer(), nullable=True),
        sa.Column("total_in_category", sa.Integer(), nullable=True),
        sa.Column("percentile", sa.Float(), nullable=True),
        sa.Column("computed_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["bundle_id"], ["app_profiles.bundle_id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("bundle_id"),
    )

    op.create_table(
        "device_tokens",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("device_token", sa.Text(), nullable=False),
        sa.Column("platform", sa.Text(), server_default="ios", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("device_token"),
    )

    op.create_table(
        "notifications_sent",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("bundle_id", sa.Text(), nullable=True),
        sa.Column("device_token", sa.Text(), nullable=True),
        sa.Column("change_id", sa.Integer(), nullable=True),
        sa.Column("sent_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["change_id"], ["policy_changes.id"]),
        sa.PrimaryKeyConstraint("id"),
    )

    op.add_column("policy_signals", sa.Column("has_transfer_safeguards", sa.Boolean(), nullable=True))
    op.add_column("policy_signals", sa.Column("collects_children_data", sa.Boolean(), nullable=True))
    op.add_column(
        "policy_signals",
        sa.Column("declared_tracking_domains", postgresql.ARRAY(sa.Text()), nullable=True),
    )

    op.add_column("risk_scores", sa.Column("verdict", sa.Text(), nullable=True))
    op.add_column("risk_scores", sa.Column("critical_count", sa.Integer(), server_default="0", nullable=True))
    op.add_column("risk_scores", sa.Column("high_count", sa.Integer(), server_default="0", nullable=True))
    op.add_column("risk_scores", sa.Column("medium_count", sa.Integer(), server_default="0", nullable=True))
    op.add_column("risk_scores", sa.Column("info_count", sa.Integer(), server_default="0", nullable=True))
    op.add_column(
        "risk_scores",
        sa.Column("fired_signals", postgresql.JSONB(), server_default="[]", nullable=True),
    )


def downgrade() -> None:
    op.drop_column("risk_scores", "fired_signals")
    op.drop_column("risk_scores", "info_count")
    op.drop_column("risk_scores", "medium_count")
    op.drop_column("risk_scores", "high_count")
    op.drop_column("risk_scores", "critical_count")
    op.drop_column("risk_scores", "verdict")
    op.drop_column("policy_signals", "declared_tracking_domains")
    op.drop_column("policy_signals", "collects_children_data")
    op.drop_column("policy_signals", "has_transfer_safeguards")
    op.drop_table("notifications_sent")
    op.drop_table("device_tokens")
    op.drop_table("category_rankings")
    op.drop_table("policy_changes")
    op.drop_table("policy_snapshots")
    op.drop_table("app_signals")
    op.drop_table("threat_signals")
