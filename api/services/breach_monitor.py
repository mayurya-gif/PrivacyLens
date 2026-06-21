"""Check emails against Have I Been Pwned (HIBP) API v3."""

import hashlib
import logging
import os
from datetime import date, datetime

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from api.models.expansion import BreachResult

logger = logging.getLogger(__name__)

HIBP_BASE = "https://haveibeenpwned.com/api/v3"


def _hibp_headers() -> dict[str, str]:
    return {
        "User-Agent": "PrivacyLens-Privacy-App/1.0",
        "Accept": "application/json",
        "hibp-api-key": os.environ.get("HIBP_API_KEY", ""),
    }


def hash_email(email: str) -> str:
    return hashlib.sha256(email.strip().lower().encode()).hexdigest()


def mask_email(email: str) -> str:
    parts = email.strip().lower().split("@")
    if len(parts) != 2:
        return "***"
    local = parts[0]
    masked_local = local[0] + "***" if len(local) > 1 else "***"
    return f"{masked_local}@{parts[1]}"


def encrypt_email(email: str) -> bytes | None:
    key = os.environ.get("BREACH_ENCRYPTION_KEY", "")
    if not key:
        return None
    try:
        from cryptography.fernet import Fernet

        return Fernet(key.encode()).encrypt(email.strip().lower().encode())
    except Exception:
        logger.exception("Failed to encrypt email for breach monitoring")
        return None


def decrypt_email(encrypted: bytes) -> str | None:
    key = os.environ.get("BREACH_ENCRYPTION_KEY", "")
    if not key:
        return None
    try:
        from cryptography.fernet import Fernet

        return Fernet(key.encode()).decrypt(encrypted).decode()
    except Exception:
        logger.exception("Failed to decrypt email for breach refresh")
        return None


async def check_breaches_for_email(email: str) -> list[dict]:
    api_key = os.environ.get("HIBP_API_KEY", "")
    if not api_key:
        logger.warning("HIBP_API_KEY not configured — skipping breach check")
        return []

    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.get(
            f"{HIBP_BASE}/breachedaccount/{email.strip().lower()}",
            headers=_hibp_headers(),
            params={"truncateResponse": "false"},
        )
        if resp.status_code == 404:
            return []
        resp.raise_for_status()
        raw = resp.json()

    breaches: list[dict] = []
    for item in raw:
        breach_date = item.get("BreachDate")
        parsed_date = None
        if breach_date:
            try:
                parsed_date = date.fromisoformat(breach_date)
            except ValueError:
                parsed_date = None
        breaches.append(
            {
                "breach_name": item.get("Name", ""),
                "breach_date": parsed_date,
                "data_classes": item.get("DataClasses", []),
                "is_sensitive": item.get("IsSensitive", False),
                "description": item.get("Description", ""),
            }
        )
    return breaches


async def upsert_breach_results(
    email_hash: str, breaches: list[dict], db: AsyncSession
) -> list[dict]:
    """Store breach results; return newly discovered breaches."""
    new_breaches: list[dict] = []
    for breach in breaches:
        name = breach["breach_name"]
        existing = await db.execute(
            select(BreachResult).where(
                BreachResult.email_hash == email_hash,
                BreachResult.breach_name == name,
            )
        )
        row = existing.scalar_one_or_none()
        if row:
            row.last_checked = datetime.utcnow()
            row.data_classes = breach.get("data_classes")
            row.is_sensitive = breach.get("is_sensitive", False)
        else:
            db.add(
                BreachResult(
                    email_hash=email_hash,
                    breach_name=name,
                    breach_date=breach.get("breach_date"),
                    data_classes=breach.get("data_classes"),
                    is_sensitive=breach.get("is_sensitive", False),
                )
            )
            new_breaches.append(breach)
    await db.flush()
    return new_breaches
