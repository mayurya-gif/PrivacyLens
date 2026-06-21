"""Weekly privacy digest generation and push delivery."""

import logging
import os
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from api.models.app_profile import AppProfile
from api.models.expansion import UserWatchlist
from api.models.threat_intel import PolicyChange
from api.services.push import send_push_notifications

logger = logging.getLogger(__name__)


async def generate_and_send_digest(device_token: str, db: AsyncSession) -> None:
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

    if changes:
        top_change, app_name = changes[0]
        title = "Weekly privacy update"
        extra = len(changes) - 1
        body = f"{app_name} changed its privacy policy."
        if extra > 0:
            suffix = "s" if extra > 1 else ""
            body += f" Plus {extra} more update{suffix}."
    else:
        title = "Weekly privacy digest"
        body = f"No changes detected across your {len(bundle_ids)} watched apps this week."

    bundle_id = os.environ.get("APNS_BUNDLE_ID", "com.privacylens.app")
    await send_push_notifications(
        tokens=[device_token],
        title=title,
        body=body,
        bundle_id=bundle_id,
        data={"type": "weekly_digest", "change_count": str(len(changes))},
    )
