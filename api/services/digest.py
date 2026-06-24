"""Weekly privacy digest generation and push delivery."""

import logging
import os
from datetime import datetime, timedelta

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from api.models.app_profile import AppProfile
from api.models.expansion import BreachEmail, BreachResult, UserWatchlist
from api.models.threat_intel import PolicyChange
from api.services.push import send_push_notifications

logger = logging.getLogger(__name__)


async def generate_and_send_digest(device_token: str, db: AsyncSession) -> None:
    """
    Enhanced weekly digest — personalised to the specific device.
    Covers: policy changes, new breaches, grade movements, top action.
    """
    watched = await db.execute(
        select(UserWatchlist.bundle_id).where(UserWatchlist.device_token == device_token)
    )
    bundle_ids = [row[0] for row in watched.all()]
    if not bundle_ids:
        return

    week_ago = datetime.utcnow() - timedelta(days=7)

    changes_result = await db.execute(
        select(PolicyChange, AppProfile.app_name)
        .join(AppProfile, AppProfile.bundle_id == PolicyChange.bundle_id)
        .where(
            PolicyChange.bundle_id.in_(bundle_ids),
            PolicyChange.detected_at > week_ago,
        )
        .order_by(PolicyChange.detected_at.desc())
        .limit(10)
    )
    raw_changes = changes_result.all()
    severity_rank = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}
    changes = sorted(
        raw_changes,
        key=lambda row: (severity_rank.get(row[0].severity, 99), -row[0].detected_at.timestamp()),
    )[:3]

    new_breaches_result = await db.execute(
        text(
            """
            SELECT br.breach_name, be.email_masked
            FROM breach_results br
            JOIN breach_emails be ON be.email_hash = br.email_hash
            WHERE be.device_token = :t
              AND br.first_detected > :since
            LIMIT 2
            """
        ),
        {"t": device_token, "since": week_ago},
    )
    new_breaches = new_breaches_result.mappings().all()

    progress_result = await db.execute(
        text(
            "SELECT total_score, current_streak_weeks FROM privacy_progress WHERE device_token = :t"
        ),
        {"t": device_token},
    )
    progress = progress_result.mappings().first()

    items = []
    if new_breaches:
        items.append(
            f"🔴 {len(new_breaches)} new data breach{'es' if len(new_breaches) > 1 else ''} detected"
        )
    if changes:
        app_name = changes[0][1]
        items.append(f"📋 {app_name} updated its privacy policy")
    if len(changes) > 1:
        items.append(f"+ {len(changes) - 1} more update{'s' if len(changes) > 2 else ''}")

    if not items and not progress:
        return

    if items:
        title = "Your weekly privacy digest"
        body = " · ".join(items[:2])
    else:
        title = "Weekly privacy digest"
        streak = progress["current_streak_weeks"] if progress else 0
        body = (
            f"No changes this week. "
            + (f"{streak}-week streak!" if streak > 1 else "Keep checking in.")
        )

    bundle_id = os.environ.get("APNS_BUNDLE_ID", "com.privacylens.app")
    await send_push_notifications(
        tokens=[device_token],
        title=title,
        body=body,
        bundle_id=bundle_id,
        data={
            "type": "weekly_digest",
            "breach_count": str(len(new_breaches)),
            "change_count": str(len(changes)),
        },
    )
