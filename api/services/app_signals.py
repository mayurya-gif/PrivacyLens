from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from api.models.threat_intel import AppSignal
from api.services.signal_detector import SignalResult


async def save_app_signals(
    bundle_id: str,
    signals: list[SignalResult],
    db: AsyncSession,
) -> None:
    await db.execute(delete(AppSignal).where(AppSignal.bundle_id == bundle_id))
    for sig in signals:
        db.add(
            AppSignal(
                bundle_id=bundle_id,
                signal_key=sig.signal_key,
                fired=sig.fired,
                evidence=sig.evidence,
            )
        )
    await db.flush()
