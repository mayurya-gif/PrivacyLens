import time
from dataclasses import dataclass

import httpx
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from api.models.app_profile import TrackerEntry

EXODUS_TRACKERS_URL = "https://reports.exodus-privacy.eu.org/api/trackers"
DDG_APP_TDS_URL = (
    "https://raw.githubusercontent.com/duckduckgo/tracker-blocklists/main/app/android-tds.json"
)
DDG_WEB_TDS_URL = "https://staticcdn.duckduckgo.com/trackerblocking/v2.1/tds.json"

TRACKER_CACHE_TTL_SECONDS = 300


@dataclass
class TrackerIndex:
    trackers: list[TrackerEntry]
    by_name: dict[str, TrackerEntry]
    by_domain: dict[str, TrackerEntry]


_tracker_cache: tuple[TrackerIndex, float] | None = None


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


def categorize_ddg(categories: list[str], fingerprinting: int = 0) -> str:
    lowered = {c.lower() for c in categories}
    if "advertising" in lowered or "ad targeting" in lowered:
        return "advertising"
    if "analytics" in lowered or "audience measurement" in lowered:
        return "analytics"
    if fingerprinting >= 2:
        return "fingerprinting"
    if "crash reporting" in lowered:
        return "crash"
    return "other"


def risk_from_category(categories: list[str], fingerprinting: int = 0) -> str:
    if any(c in categories for c in ["Advertising", "Fingerprinting", "Profiling"]):
        return "high"
    if fingerprinting >= 2:
        return "high"
    if "Analytics" in categories or "analytics" in [c.lower() for c in categories]:
        return "medium"
    return "low"


def _merge_unique(existing: list[str] | None, new_items: list[str]) -> list[str]:
    merged = list(existing or [])
    seen = {item.lower() for item in merged}
    for item in new_items:
        if item and item.lower() not in seen:
            merged.append(item)
            seen.add(item.lower())
    return merged


async def _find_tracker(db: AsyncSession, name: str) -> TrackerEntry | None:
    result = await db.execute(
        select(TrackerEntry).where(func.lower(TrackerEntry.name) == name.lower())
    )
    tracker = result.scalar_one_or_none()
    if tracker:
        return tracker

    if len(name) >= 3:
        result = await db.execute(
            select(TrackerEntry).where(
                or_(
                    TrackerEntry.code_signature.ilike(f"%{name}%"),
                    TrackerEntry.aliases.contains([name]),
                )
            )
        )
        return result.scalars().first()
    return None


async def _upsert_tracker(
    db: AsyncSession,
    *,
    name: str,
    source: str,
    code_signature: str = "",
    network_signature: str = "",
    domains: list[str] | None = None,
    aliases: list[str] | None = None,
    categories: list[str] | None = None,
    fingerprinting: int = 0,
) -> bool:
    """Insert or update a tracker entry. Returns True if newly created."""
    categories = categories or []
    tracker = await _find_tracker(db, name)

    if tracker is None:
        db.add(
            TrackerEntry(
                name=name,
                code_signature=code_signature or None,
                network_signature=network_signature or None,
                domains=domains or [],
                aliases=aliases or [],
                category=categorize_ddg(categories, fingerprinting)
                if source.startswith("ddg")
                else categorize(categories),
                risk_level=risk_from_category(categories, fingerprinting),
                source=source,
            )
        )
        return True

    if code_signature:
        tracker.code_signature = code_signature
    if network_signature:
        tracker.network_signature = network_signature
    tracker.domains = _merge_unique(tracker.domains, domains or [])
    tracker.aliases = _merge_unique(tracker.aliases, aliases or [])
    tracker.category = tracker.category or (
        categorize_ddg(categories, fingerprinting)
        if source.startswith("ddg")
        else categorize(categories)
    )
    tracker.risk_level = tracker.risk_level or risk_from_category(categories, fingerprinting)
    if tracker.source and source not in tracker.source:
        tracker.source = f"{tracker.source},{source}"
    else:
        tracker.source = tracker.source or source
    return False


async def _refresh_exodus(db: AsyncSession) -> int:
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.get(EXODUS_TRACKERS_URL)
        resp.raise_for_status()
        trackers = resp.json().get("trackers", {})

    created = 0
    for data in trackers.values():
        name = data.get("name")
        if not name:
            continue
        is_new = await _upsert_tracker(
            db,
            name=name,
            source="exodus",
            code_signature=data.get("code_signature", ""),
            network_signature=data.get("network_signature", ""),
            categories=data.get("categories", []),
        )
        if is_new:
            created += 1

    await db.flush()
    return created


async def _refresh_ddg_app_packages(db: AsyncSession) -> int:
    async with httpx.AsyncClient(timeout=45) as client:
        resp = await client.get(DDG_APP_TDS_URL)
        resp.raise_for_status()
        data = resp.json()

    created = 0
    for package_name, owner_name in data.get("packageNames", {}).items():
        if not package_name or not owner_name:
            continue
        is_new = await _upsert_tracker(
            db,
            name=owner_name,
            source="ddg_app",
            code_signature=package_name,
            aliases=[package_name],
            categories=["Analytics"],
        )
        if is_new:
            created += 1

    await db.flush()
    return created


async def _refresh_ddg_web_domains(db: AsyncSession) -> int:
    async with httpx.AsyncClient(timeout=60) as client:
        resp = await client.get(DDG_WEB_TDS_URL)
        resp.raise_for_status()
        data = resp.json()

    created = 0
    for domain, tracker_data in data.get("trackers", {}).items():
        owner = tracker_data.get("owner", {})
        owner_name = owner.get("displayName") or owner.get("name")
        if not owner_name:
            continue

        categories = tracker_data.get("categories", [])
        fingerprinting = tracker_data.get("fingerprinting", 0)
        default_action = tracker_data.get("default", "block")
        if default_action == "ignore" and fingerprinting < 2:
            continue

        is_new = await _upsert_tracker(
            db,
            name=owner_name,
            source="ddg_web",
            domains=[domain],
            aliases=[domain],
            categories=categories,
            fingerprinting=fingerprinting,
        )
        if is_new:
            created += 1

    await db.flush()
    return created


async def refresh_tracker_database(db: AsyncSession) -> dict[str, int]:
    """Pull latest tracker signatures from Exodus and DuckDuckGo, upsert into local DB."""
    exodus_created = await _refresh_exodus(db)
    ddg_app_created = await _refresh_ddg_app_packages(db)
    ddg_web_created = await _refresh_ddg_web_domains(db)
    invalidate_tracker_cache()

    return {
        "exodus_created": exodus_created,
        "ddg_app_created": ddg_app_created,
        "ddg_web_created": ddg_web_created,
        "total_created": exodus_created + ddg_app_created + ddg_web_created,
    }


async def load_all_trackers(db: AsyncSession) -> list[TrackerEntry]:
    result = await db.execute(select(TrackerEntry))
    return list(result.scalars().all())


def _normalize_tracker_key(value: str) -> str:
    return value.lower().strip().replace("_", "").replace("-", "").replace(".", "")


def _build_tracker_index(trackers: list[TrackerEntry]) -> TrackerIndex:
    by_name: dict[str, TrackerEntry] = {}
    by_domain: dict[str, TrackerEntry] = {}

    for tracker in trackers:
        keys = {tracker.name, tracker.code_signature or "", *(tracker.aliases or [])}
        for key in keys:
            normalized = _normalize_tracker_key(key)
            if normalized:
                by_name.setdefault(normalized, tracker)

        for domain in tracker.domains or []:
            by_domain[domain.lower()] = tracker

    return TrackerIndex(trackers=trackers, by_name=by_name, by_domain=by_domain)


async def load_trackers_indexed(db: AsyncSession) -> TrackerIndex:
    global _tracker_cache

    now = time.monotonic()
    if _tracker_cache and now - _tracker_cache[1] < TRACKER_CACHE_TTL_SECONDS:
        return _tracker_cache[0]

    trackers = await load_all_trackers(db)
    index = _build_tracker_index(trackers)
    _tracker_cache = (index, now)
    return index


def invalidate_tracker_cache() -> None:
    global _tracker_cache
    _tracker_cache = None
