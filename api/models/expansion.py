from datetime import date, datetime

from sqlalchemy import Boolean, Date, ForeignKey, Integer, LargeBinary, Text, func
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column

from api.models.app_profile import Base


class BreachEmail(Base):
    __tablename__ = "breach_emails"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    device_token: Mapped[str] = mapped_column(
        Text, ForeignKey("device_tokens.device_token", ondelete="CASCADE"), nullable=False
    )
    email_hash: Mapped[str] = mapped_column(Text, nullable=False)
    email_masked: Mapped[str] = mapped_column(Text, nullable=False)
    email_encrypted: Mapped[bytes | None] = mapped_column(LargeBinary)
    verified: Mapped[bool] = mapped_column(Boolean, default=False)
    added_at: Mapped[datetime] = mapped_column(server_default=func.now())


class BreachResult(Base):
    __tablename__ = "breach_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    email_hash: Mapped[str] = mapped_column(Text, nullable=False)
    breach_name: Mapped[str] = mapped_column(Text, nullable=False)
    breach_date: Mapped[date | None] = mapped_column(Date)
    data_classes: Mapped[list[str] | None] = mapped_column(ARRAY(Text))
    is_sensitive: Mapped[bool] = mapped_column(Boolean, default=False)
    first_detected: Mapped[datetime] = mapped_column(server_default=func.now())
    last_checked: Mapped[datetime] = mapped_column(server_default=func.now())
    notified: Mapped[bool] = mapped_column(Boolean, default=False)


class UserWatchlist(Base):
    __tablename__ = "user_watchlist"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    device_token: Mapped[str] = mapped_column(
        Text, ForeignKey("device_tokens.device_token", ondelete="CASCADE"), nullable=False
    )
    bundle_id: Mapped[str] = mapped_column(
        Text, ForeignKey("app_profiles.bundle_id", ondelete="CASCADE"), nullable=False
    )
    added_at: Mapped[datetime] = mapped_column(server_default=func.now())


class RemovalProfile(Base):
    __tablename__ = "removal_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    device_token: Mapped[str] = mapped_column(
        Text, ForeignKey("device_tokens.device_token", ondelete="CASCADE"), nullable=False
    )
    external_profile_id: Mapped[str | None] = mapped_column(Text)
    provider: Mapped[str] = mapped_column(Text, default="onerep")
    status: Mapped[str] = mapped_column(Text, default="pending")
    sites_found: Mapped[int] = mapped_column(Integer, default=0)
    sites_removed: Mapped[int] = mapped_column(Integer, default=0)
    last_synced: Mapped[datetime | None] = mapped_column()
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
