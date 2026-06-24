"""
PrivacyLens — Phase 22C
Full re-scoring job: grades all existing apps under Model v2.0.

Usage:
    DRY_RUN=true python -m api.jobs.rescore_all
    python -m api.jobs.rescore_all
"""

from __future__ import annotations

import asyncio
import json
import logging
import os

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from api.database import async_session_factory
from api.models.app_profile import AppProfile, PolicySignal, RiskScore as RiskScoreModel
from api.models.expansion import UserWatchlist
from api.models.threat_intel import AppSignal
from api.models.vagueness import VaguenessScore as VaguenessScoreModel
from api.services.policy_fetcher import resolve_policy_text
from api.services.push import send_push_notifications
from api.services.scorer import (
    OVERRIDE_GRADE_ORDER,
    apply_grade_override,
    grade_changed_notification_text,
)
from api.services.vagueness_persistence import compute_and_save_vagueness_score
from api.services.vagueness_scorer import score_policy

logger = logging.getLogger(__name__)

MAX_NOTIFICATIONS_PER_RUN = 2
BATCH_SIZE = 20
DRY_RUN = os.environ.get("DRY_RUN", "false").lower() == "true"


async def archive_existing_scores(db: AsyncSession) -> None:
    """Archive current risk scores before first v2.0 re-score."""
    await db.execute(
        text(
            """
            INSERT INTO risk_scores_archive (
                bundle_id, overall_grade, overall_score,
                collection_score, sharing_score, consistency_score,
                high_risk_sdks, sells_data, verdict,
                model_version, original_computed_at
            )
            SELECT
                bundle_id, overall_grade, overall_score,
                collection_score, sharing_score, consistency_score,
                high_risk_sdks, sells_data, verdict,
                COALESCE(model_version, 'v1.0'),
                computed_at
            FROM risk_scores
            WHERE bundle_id NOT IN (
                SELECT DISTINCT bundle_id FROM risk_scores_archive
            )
            """
        )
    )
    await db.flush()


async def rescore_all(db: AsyncSession) -> dict:
    """Main entry point. Re-scores all apps under Model v2.0."""
    summary = {
        "total_apps": 0,
        "rescored": 0,
        "grade_improved": 0,
        "grade_unchanged": 0,
        "grade_worsened": 0,
        "notifications_sent": 0,
        "errors": 0,
        "dry_run": DRY_RUN,
    }

    if not DRY_RUN:
        await archive_existing_scores(db)

    watchlist_result = await db.execute(select(UserWatchlist.bundle_id).distinct())
    watchlist_ids = {row[0] for row in watchlist_result.all()}

    apps_result = await db.execute(select(AppProfile.bundle_id))
    all_ids = [row[0] for row in apps_result.all()]
    other_ids = [bid for bid in all_ids if bid not in watchlist_ids]
    ordered_ids = list(watchlist_ids) + other_ids
    summary["total_apps"] = len(ordered_ids)

    if DRY_RUN:
        logger.info("DRY RUN — would process %d apps", len(ordered_ids))

    notifications_queued: list[dict] = []

    for i in range(0, len(ordered_ids), BATCH_SIZE):
        batch = ordered_ids[i : i + BATCH_SIZE]
        results = await asyncio.gather(
            *[_rescore_one(bundle_id, db) for bundle_id in batch],
            return_exceptions=True,
        )

        for bundle_id, result in zip(batch, results):
            if isinstance(result, Exception):
                logger.error("Error re-scoring %s: %s", bundle_id, result)
                summary["errors"] += 1
                continue

            old_grade, new_grade, override_reason, app_name = result
            summary["rescored"] += 1

            old_idx = (
                OVERRIDE_GRADE_ORDER.index(old_grade)
                if old_grade in OVERRIDE_GRADE_ORDER
                else 0
            )
            new_idx = (
                OVERRIDE_GRADE_ORDER.index(new_grade)
                if new_grade in OVERRIDE_GRADE_ORDER
                else 0
            )

            if new_idx > old_idx:
                summary["grade_worsened"] += 1
                if bundle_id in watchlist_ids:
                    notifications_queued.append(
                        {
                            "bundle_id": bundle_id,
                            "app_name": app_name,
                            "old_grade": old_grade,
                            "new_grade": new_grade,
                            "override_reason": override_reason,
                            "severity_delta": new_idx - old_idx,
                        }
                    )
            elif new_idx < old_idx:
                summary["grade_improved"] += 1
            else:
                summary["grade_unchanged"] += 1

        logger.info("Batch %d: processed %d apps", i // BATCH_SIZE + 1, len(batch))
        await asyncio.sleep(0.5)

    notifications_queued.sort(key=lambda n: n["severity_delta"], reverse=True)
    notifications_to_send = notifications_queued[:MAX_NOTIFICATIONS_PER_RUN]

    if not DRY_RUN:
        for notif in notifications_to_send:
            try:
                token_result = await db.execute(
                    select(UserWatchlist.device_token).where(
                        UserWatchlist.bundle_id == notif["bundle_id"]
                    )
                )
                tokens = list({row[0] for row in token_result.all() if row[0]})

                if tokens:
                    title, body = grade_changed_notification_text(
                        app_name=notif["app_name"],
                        old_grade=notif["old_grade"],
                        new_grade=notif["new_grade"],
                        override_reason=notif["override_reason"],
                    )
                    await send_push_notifications(
                        tokens=tokens,
                        title=title,
                        body=body,
                        bundle_id=notif["bundle_id"],
                        data={
                            "type": "grade_change",
                            "bundle_id": notif["bundle_id"],
                            "old_grade": notif["old_grade"],
                            "new_grade": notif["new_grade"],
                        },
                    )
                    summary["notifications_sent"] += 1
            except Exception as exc:
                logger.error("Notification error for %s: %s", notif["bundle_id"], exc)
    else:
        logger.info("DRY RUN — would send %d notifications", len(notifications_to_send))

    logger.info("Re-scoring complete: %s", summary)
    return summary


async def _rescore_one(
    bundle_id: str,
    db: AsyncSession,
) -> tuple[str, str, str | None, str]:
    """Re-score a single app under Model v2.0."""
    profile_result = await db.execute(
        select(AppProfile).where(AppProfile.bundle_id == bundle_id)
    )
    profile = profile_result.scalar_one_or_none()
    app_name = profile.app_name if profile else bundle_id

    score_result = await db.execute(
        select(RiskScoreModel)
        .where(RiskScoreModel.bundle_id == bundle_id)
        .order_by(RiskScoreModel.computed_at.desc())
        .limit(1)
    )
    old_row = score_result.scalar_one_or_none()

    old_grade = old_row.overall_grade if old_row else "A"

    if old_row and old_row.model_version == "v2.0":
        return old_grade, old_grade, old_row.override_reason, app_name

    policy_result = await db.execute(
        select(PolicySignal.raw_policy_text)
        .where(PolicySignal.bundle_id == bundle_id)
        .order_by(PolicySignal.analyzed_at.desc())
        .limit(1)
    )
    policy_text = policy_result.scalar_one_or_none() or ""

    if len(policy_text.strip()) < 200 and profile:
        from api.services.appstore import fetch_app_metadata

        metadata = await fetch_app_metadata(bundle_id)
        if metadata:
            resolved_text, _ = await resolve_policy_text(
                profile.privacy_policy_url,
                profile.apple_id,
                metadata.get("seller_url"),
            )
            if resolved_text:
                policy_text = resolved_text

    signal_result = await db.execute(
        select(AppSignal.signal_key).where(
            AppSignal.bundle_id == bundle_id,
            AppSignal.fired.is_(True),
        )
    )
    fired_keys = [row[0] for row in signal_result.all()]

    v_score = score_policy(policy_text or " ")
    new_consistency = v_score.overall_score / 100.0

    collection = old_row.collection_score if old_row else 1.0
    sharing = old_row.sharing_score if old_row else 1.0

    new_overall = collection * 0.40 + sharing * 0.40 + new_consistency * 0.20

    if new_overall >= 0.80:
        computed_grade = "A"
    elif new_overall >= 0.65:
        computed_grade = "B"
    elif new_overall >= 0.50:
        computed_grade = "C"
    elif new_overall >= 0.35:
        computed_grade = "D"
    else:
        computed_grade = "F"

    final_grade, override_reason = apply_grade_override(computed_grade, fired_keys)

    if not DRY_RUN:
        await db.execute(
            text(
                """
                UPDATE risk_scores SET
                    overall_grade     = :og,
                    overall_score     = :os,
                    consistency_score = :cs,
                    computed_grade    = :cg,
                    override_reason   = :oreason,
                    model_version     = 'v2.0',
                    computed_at       = NOW()
                WHERE bundle_id = :b
                """
            ),
            {
                "og": final_grade,
                "os": round(new_overall, 4),
                "cs": round(new_consistency, 4),
                "cg": computed_grade,
                "oreason": override_reason,
                "b": bundle_id,
            },
        )

        vagueness_result = await db.execute(
            select(VaguenessScoreModel)
            .where(VaguenessScoreModel.bundle_id == bundle_id)
            .limit(1)
        )
        if vagueness_result.scalar_one_or_none() is None and policy_text.strip():
            await compute_and_save_vagueness_score(
                bundle_id,
                app_name,
                policy_text,
                db,
            )
        else:
            await db.execute(
                text(
                    """
                    UPDATE vagueness_scores SET
                        overall_score  = :s,
                        grade          = :g,
                        grade_letter   = :gl,
                        computed_at    = NOW()
                    WHERE bundle_id = :b
                    """
                ),
                {
                    "s": v_score.overall_score,
                    "g": v_score.grade,
                    "gl": v_score.grade_letter,
                    "b": bundle_id,
                },
            )
        await db.flush()

    return old_grade, final_grade, override_reason, app_name


async def main() -> None:
    async with async_session_factory() as db:
        summary = await rescore_all(db)
        await db.commit()
        print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())
