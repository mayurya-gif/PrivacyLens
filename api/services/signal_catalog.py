from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from api.data.seed_signals import SIGNALS
from api.models.threat_intel import ThreatSignal


async def load_signal_catalogue(db: AsyncSession) -> dict[str, dict]:
    result = await db.execute(select(ThreatSignal))
    rows = result.scalars().all()
    if not rows:
        return {
            s["signal_key"]: {
                "tier": s["tier"],
                "arc": s["arc"],
                "score_penalty": s["score_penalty"],
                "title": s["title"],
            }
            for s in SIGNALS
        }
    return {
        row.signal_key: {
            "tier": row.tier,
            "arc": row.arc,
            "score_penalty": row.score_penalty,
            "title": row.title,
        }
        for row in rows
    }
