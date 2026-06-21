import hashlib
import json
import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from api.models.threat_intel import PolicyChange, PolicySnapshot, ThreatSignal
from api.services.signal_detector import SignalResult

logger = logging.getLogger(__name__)

GRADE_ORDER = {"A": 0, "B": 1, "C": 2, "D": 3, "F": 4}


async def snapshot_and_diff(
    bundle_id: str,
    new_policy_text: str,
    new_signals: list[SignalResult],
    new_grade: str,
    db: AsyncSession,
) -> list[dict]:
    """Compare new policy snapshot against last stored snapshot."""
    policy_hash = hashlib.sha256((new_policy_text or "").encode()).hexdigest()
    fired_keys = [s.signal_key for s in new_signals if s.fired]

    result = await db.execute(
        select(PolicySnapshot)
        .where(PolicySnapshot.bundle_id == bundle_id)
        .order_by(PolicySnapshot.captured_at.desc())
        .limit(1)
    )
    last = result.scalar_one_or_none()

    if last is None:
        await _store_snapshot(bundle_id, policy_hash, new_policy_text, fired_keys, new_grade, db)
        return []

    if last.policy_hash == policy_hash:
        return []

    old_signals = set((last.signals_snapshot or {}).get("fired_signals", []))
    new_signal_keys = set(fired_keys)
    changes: list[dict] = []

    for key in new_signal_keys - old_signals:
        meta = await _get_signal_meta(db, key)
        if meta and meta.tier in ("critical", "high"):
            changes.append(
                {
                    "bundle_id": bundle_id,
                    "change_type": "signal_added",
                    "severity": meta.tier,
                    "description": f"New {meta.tier} risk detected: {meta.title}",
                    "old_value": None,
                    "new_value": key,
                }
            )

    for key in old_signals - new_signal_keys:
        meta = await _get_signal_meta(db, key)
        if meta and meta.tier in ("critical", "high"):
            changes.append(
                {
                    "bundle_id": bundle_id,
                    "change_type": "signal_removed",
                    "severity": "info",
                    "description": f"Risk resolved: {meta.title} is no longer detected.",
                    "old_value": key,
                    "new_value": None,
                }
            )

    if last.grade_snapshot and last.grade_snapshot != new_grade:
        old_rank = GRADE_ORDER.get(last.grade_snapshot, 2)
        new_rank = GRADE_ORDER.get(new_grade, 2)
        severity = (
            "critical"
            if new_rank > old_rank and new_grade in ("D", "F") and last.grade_snapshot in ("A", "B")
            else "medium"
        )
        direction = "worsened" if new_rank > old_rank else "improved"
        changes.append(
            {
                "bundle_id": bundle_id,
                "change_type": "grade_changed",
                "severity": severity,
                "description": (
                    f"Privacy grade changed from {last.grade_snapshot} to {new_grade}. "
                    f"This app's practices have {direction}."
                ),
                "old_value": last.grade_snapshot,
                "new_value": new_grade,
            }
        )

    await _store_snapshot(bundle_id, policy_hash, new_policy_text, fired_keys, new_grade, db)

    for change in changes:
        db.add(PolicyChange(**change))

    return changes


async def _get_signal_meta(db: AsyncSession, signal_key: str) -> ThreatSignal | None:
    result = await db.execute(
        select(ThreatSignal).where(ThreatSignal.signal_key == signal_key)
    )
    return result.scalar_one_or_none()


async def _store_snapshot(
    bundle_id: str,
    policy_hash: str,
    policy_text: str,
    fired_keys: list[str],
    grade: str,
    db: AsyncSession,
) -> None:
    db.add(
        PolicySnapshot(
            bundle_id=bundle_id,
            policy_hash=policy_hash,
            policy_text=(policy_text or "")[:50000],
            signals_snapshot={"fired_signals": fired_keys},
            grade_snapshot=grade,
        )
    )


async def get_policy_changes(bundle_id: str, db: AsyncSession, *, limit: int = 20) -> list[PolicyChange]:
    result = await db.execute(
        select(PolicyChange)
        .where(PolicyChange.bundle_id == bundle_id)
        .order_by(PolicyChange.detected_at.desc())
        .limit(limit)
    )
    return list(result.scalars().all())
