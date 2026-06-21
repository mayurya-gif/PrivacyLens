from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from api.models.threat_intel import AppSignal, ThreatSignal


async def get_grouped_app_signals(bundle_id: str, db: AsyncSession) -> dict[str, list[dict]]:
    result = await db.execute(
        select(AppSignal, ThreatSignal)
        .join(ThreatSignal, ThreatSignal.signal_key == AppSignal.signal_key)
        .where(AppSignal.bundle_id == bundle_id, AppSignal.fired.is_(True))
    )
    grouped: dict[str, list[dict]] = {
        "critical": [],
        "high": [],
        "medium": [],
        "info": [],
    }
    tier_order = {"critical": 1, "high": 2, "medium": 3, "info": 4}

    rows = sorted(result.all(), key=lambda r: tier_order.get(r[1].tier, 99))

    for app_sig, threat in rows:
        grouped[threat.tier].append(
            {
                "signalKey": threat.signal_key,
                "tier": threat.tier,
                "title": threat.title,
                "description": threat.description,
                "source": threat.source,
                "evidence": app_sig.evidence,
                "detectedAt": app_sig.detected_at.isoformat() if app_sig.detected_at else None,
            }
        )
    return grouped
