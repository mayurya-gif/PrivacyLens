import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from api.models.app_profile import TrackerEntry

EXODUS_TRACKERS_URL = "https://reports.exodus-privacy.eu.org/api/trackers"


def categorize(categories: list[str]) -> str:
    if "Advertising" in categories:
        return "advertising"
    if "Analytics" in categories:
        return "analytics"
    if "Fingerprinting" in categories:
        return "fingerprinting"
    if "Crash reporting" in categories:
        return "crash"
    return "other"


def risk_from_category(categories: list[str]) -> str:
    if any(c in categories for c in ["Advertising", "Fingerprinting", "Profiling"]):
        return "high"
    if "Analytics" in categories:
        return "medium"
    return "low"


async def refresh_tracker_database(db: AsyncSession) -> int:
    """Pull latest tracker signatures from Exodus and upsert into local DB."""
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.get(EXODUS_TRACKERS_URL)
        resp.raise_for_status()
        trackers = resp.json().get("trackers", {})

    count = 0
    for _tracker_id, data in trackers.items():
        name = data.get("name")
        if not name:
            continue
        existing = await db.execute(select(TrackerEntry).where(TrackerEntry.name == name))
        if existing.scalar_one_or_none() is None:
            db.add(
                TrackerEntry(
                    name=name,
                    code_signature=data.get("code_signature", ""),
                    category=categorize(data.get("categories", [])),
                    risk_level=risk_from_category(data.get("categories", [])),
                    source="exodus",
                )
            )
            count += 1
        else:
            tracker = existing.scalar_one()
            tracker.code_signature = data.get("code_signature", "")
            tracker.category = categorize(data.get("categories", []))
            tracker.risk_level = risk_from_category(data.get("categories", []))

    await db.flush()
    return count


async def cross_reference_sdks(
    declared_sdks: list[str], db: AsyncSession
) -> list[dict]:
    """Match declared SDK names against the tracker database."""
    if not declared_sdks:
        return []

    result = await db.execute(select(TrackerEntry))
    all_trackers = result.scalars().all()
    matches = []

    for sdk_name in declared_sdks:
        sdk_lower = sdk_name.lower()
        for tracker in all_trackers:
            if sdk_lower in tracker.name.lower() or tracker.name.lower() in sdk_lower:
                matches.append(
                    {
                        "sdk_name": sdk_name,
                        "tracker_category": tracker.category,
                        "risk_level": tracker.risk_level,
                        "data_shared_with": tracker.name,
                    }
                )
                break

    return matches
