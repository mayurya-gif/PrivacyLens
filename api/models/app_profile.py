from datetime import datetime

from sqlalchemy import Boolean, CHAR, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class AppProfile(Base):
    __tablename__ = "app_profiles"

    bundle_id: Mapped[str] = mapped_column(Text, primary_key=True)
    app_name: Mapped[str] = mapped_column(Text, nullable=False)
    developer_name: Mapped[str | None] = mapped_column(Text)
    app_store_url: Mapped[str | None] = mapped_column(Text)
    icon_url: Mapped[str | None] = mapped_column(Text)
    category: Mapped[str | None] = mapped_column(Text)
    privacy_policy_url: Mapped[str | None] = mapped_column(Text)
    apple_id: Mapped[str | None] = mapped_column(Text)
    last_analyzed_at: Mapped[datetime | None] = mapped_column()
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())

    nutrition_labels: Mapped[list["NutritionLabel"]] = relationship(back_populates="app")
    policy_signals: Mapped[list["PolicySignal"]] = relationship(back_populates="app")
    sdk_matches: Mapped[list["SdkMatch"]] = relationship(back_populates="app")
    risk_scores: Mapped[list["RiskScore"]] = relationship(back_populates="app")
    discrepancies: Mapped[list["Discrepancy"]] = relationship(back_populates="app")


class NutritionLabel(Base):
    __tablename__ = "nutrition_labels"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    bundle_id: Mapped[str] = mapped_column(Text, ForeignKey("app_profiles.bundle_id"))
    data_types: Mapped[dict | None] = mapped_column(JSONB)
    is_tracking: Mapped[bool | None] = mapped_column(Boolean)
    tracking_domains: Mapped[list[str] | None] = mapped_column(ARRAY(Text))
    declared_sdks: Mapped[list[str] | None] = mapped_column(ARRAY(Text))
    fetched_at: Mapped[datetime] = mapped_column(server_default=func.now())

    app: Mapped["AppProfile"] = relationship(back_populates="nutrition_labels")


class PolicySignal(Base):
    __tablename__ = "policy_signals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    bundle_id: Mapped[str] = mapped_column(Text, ForeignKey("app_profiles.bundle_id"))
    sells_data: Mapped[bool | None] = mapped_column(Boolean)
    named_third_parties: Mapped[list[str] | None] = mapped_column(ARRAY(Text))
    retention_period: Mapped[str | None] = mapped_column(Text)
    has_opt_out: Mapped[bool | None] = mapped_column(Boolean)
    transfers_internationally: Mapped[bool | None] = mapped_column(Boolean)
    has_transfer_safeguards: Mapped[bool | None] = mapped_column(Boolean)
    collects_children_data: Mapped[bool | None] = mapped_column(Boolean)
    declared_tracking_domains: Mapped[list[str] | None] = mapped_column(ARRAY(Text))
    red_flags: Mapped[list[str] | None] = mapped_column(ARRAY(Text))
    raw_policy_text: Mapped[str | None] = mapped_column(Text)
    analyzed_at: Mapped[datetime] = mapped_column(server_default=func.now())

    app: Mapped["AppProfile"] = relationship(back_populates="policy_signals")


class SdkMatch(Base):
    __tablename__ = "sdk_matches"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    bundle_id: Mapped[str] = mapped_column(Text, ForeignKey("app_profiles.bundle_id"))
    sdk_name: Mapped[str | None] = mapped_column(Text)
    tracker_category: Mapped[str | None] = mapped_column(Text)
    risk_level: Mapped[str | None] = mapped_column(Text)
    data_shared_with: Mapped[str | None] = mapped_column(Text)

    app: Mapped["AppProfile"] = relationship(back_populates="sdk_matches")


class RiskScore(Base):
    __tablename__ = "risk_scores"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    bundle_id: Mapped[str] = mapped_column(Text, ForeignKey("app_profiles.bundle_id"))
    overall_grade: Mapped[str | None] = mapped_column(CHAR(1))
    overall_score: Mapped[float | None] = mapped_column(Float)
    collection_score: Mapped[float | None] = mapped_column(Float)
    sharing_score: Mapped[float | None] = mapped_column(Float)
    consistency_score: Mapped[float | None] = mapped_column(Float)
    high_risk_sdks: Mapped[int | None] = mapped_column(Integer)
    sells_data: Mapped[bool | None] = mapped_column(Boolean)
    verdict: Mapped[str | None] = mapped_column(Text)
    critical_count: Mapped[int | None] = mapped_column(Integer, default=0)
    high_count: Mapped[int | None] = mapped_column(Integer, default=0)
    medium_count: Mapped[int | None] = mapped_column(Integer, default=0)
    info_count: Mapped[int | None] = mapped_column(Integer, default=0)
    fired_signals: Mapped[list | None] = mapped_column(JSONB, default=list)
    model_version: Mapped[str | None] = mapped_column(Text, default="v1.0")
    computed_grade: Mapped[str | None] = mapped_column(Text)
    override_reason: Mapped[str | None] = mapped_column(Text)
    computed_at: Mapped[datetime] = mapped_column(server_default=func.now())

    app: Mapped["AppProfile"] = relationship(back_populates="risk_scores")


class Discrepancy(Base):
    __tablename__ = "discrepancies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    bundle_id: Mapped[str] = mapped_column(Text, ForeignKey("app_profiles.bundle_id"))
    flag_type: Mapped[str | None] = mapped_column(Text)
    description: Mapped[str | None] = mapped_column(Text)
    severity: Mapped[str | None] = mapped_column(Text)

    app: Mapped["AppProfile"] = relationship(back_populates="discrepancies")


class TrackerEntry(Base):
    __tablename__ = "tracker_entries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    code_signature: Mapped[str | None] = mapped_column(Text)
    network_signature: Mapped[str | None] = mapped_column(Text)
    domains: Mapped[list[str] | None] = mapped_column(ARRAY(Text))
    aliases: Mapped[list[str] | None] = mapped_column(ARRAY(Text))
    category: Mapped[str | None] = mapped_column(Text)
    risk_level: Mapped[str | None] = mapped_column(Text)
    source: Mapped[str | None] = mapped_column(Text)
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now(), onupdate=func.now())
