from datetime import datetime

from sqlalchemy import Boolean, CHAR, Float, ForeignKey, Integer, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from api.models.app_profile import Base


class ThreatSignal(Base):
    __tablename__ = "threat_signals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    signal_key: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    tier: Mapped[str] = mapped_column(Text, nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    source: Mapped[str] = mapped_column(Text, nullable=False)
    score_penalty: Mapped[float] = mapped_column(Float, default=0.0)
    arc: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class AppSignal(Base):
    __tablename__ = "app_signals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    bundle_id: Mapped[str] = mapped_column(Text, ForeignKey("app_profiles.bundle_id", ondelete="CASCADE"))
    signal_key: Mapped[str] = mapped_column(Text, ForeignKey("threat_signals.signal_key"))
    fired: Mapped[bool] = mapped_column(Boolean, default=True)
    evidence: Mapped[str | None] = mapped_column(Text)
    detected_at: Mapped[datetime] = mapped_column(server_default=func.now())


class PolicySnapshot(Base):
    __tablename__ = "policy_snapshots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    bundle_id: Mapped[str] = mapped_column(Text, ForeignKey("app_profiles.bundle_id", ondelete="CASCADE"))
    policy_hash: Mapped[str] = mapped_column(Text, nullable=False)
    policy_text: Mapped[str] = mapped_column(Text, nullable=False)
    signals_snapshot: Mapped[dict | None] = mapped_column(JSONB)
    grade_snapshot: Mapped[str | None] = mapped_column(CHAR(1))
    captured_at: Mapped[datetime] = mapped_column(server_default=func.now())


class PolicyChange(Base):
    __tablename__ = "policy_changes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    bundle_id: Mapped[str] = mapped_column(Text, ForeignKey("app_profiles.bundle_id", ondelete="CASCADE"))
    change_type: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    old_value: Mapped[str | None] = mapped_column(Text)
    new_value: Mapped[str | None] = mapped_column(Text)
    detected_at: Mapped[datetime] = mapped_column(server_default=func.now())


class CategoryRanking(Base):
    __tablename__ = "category_rankings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    bundle_id: Mapped[str] = mapped_column(Text, ForeignKey("app_profiles.bundle_id", ondelete="CASCADE"), unique=True)
    category: Mapped[str] = mapped_column(Text, nullable=False)
    rank_in_category: Mapped[int | None] = mapped_column(Integer)
    total_in_category: Mapped[int | None] = mapped_column(Integer)
    percentile: Mapped[float | None] = mapped_column(Float)
    computed_at: Mapped[datetime] = mapped_column(server_default=func.now())


class DeviceToken(Base):
    __tablename__ = "device_tokens"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    device_token: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    platform: Mapped[str] = mapped_column(Text, default="ios")
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class NotificationSent(Base):
    __tablename__ = "notifications_sent"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    bundle_id: Mapped[str | None] = mapped_column(Text)
    device_token: Mapped[str | None] = mapped_column(Text)
    change_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("policy_changes.id"))
    sent_at: Mapped[datetime] = mapped_column(server_default=func.now())
