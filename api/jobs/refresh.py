import logging

from sqlalchemy import select

from api.database import async_session_factory
from api.models.app_profile import AppProfile
from api.services.analyzer import analyze_app
from api.services.peer_comparison import compute_category_rankings
from api.services.tracker_db import refresh_tracker_database

logger = logging.getLogger(__name__)


async def refresh_breach_monitoring():
    """Nightly job: re-check registered emails for new breaches."""
    import os

    from api.models.expansion import BreachEmail
    from api.services.breach_monitor import (
        check_breaches_for_email,
        decrypt_email,
        upsert_breach_results,
    )
    from api.services.push import send_push_notifications

    if not os.environ.get("BREACH_ENCRYPTION_KEY"):
        logger.info("BREACH_ENCRYPTION_KEY not set — skipping breach refresh")
        return

    async with async_session_factory() as session:
        result = await session.execute(
            select(BreachEmail).where(BreachEmail.verified.is_(True))
        )
        registered = result.scalars().all()

        for row in registered:
            if not row.email_encrypted:
                continue
            try:
                email = decrypt_email(row.email_encrypted)
                if not email:
                    continue
                breaches = await check_breaches_for_email(email)
                new_breaches = await upsert_breach_results(row.email_hash, breaches, session)

                if new_breaches:
                    most_severe = next(
                        (b for b in new_breaches if b.get("is_sensitive")),
                        new_breaches[0],
                    )
                    bundle_id = os.environ.get("APNS_BUNDLE_ID", "com.privacylens.app")
                    await send_push_notifications(
                        tokens=[row.device_token],
                        title="New data breach detected",
                        body=(
                            f"Your data appeared in the {most_severe['breach_name']} breach. "
                            "Tap to see what was exposed."
                        ),
                        bundle_id=bundle_id,
                        data={
                            "type": "breach_alert",
                            "breach_name": most_severe["breach_name"],
                        },
                    )
                await session.commit()
            except Exception:
                logger.exception("Breach refresh error for %s", row.email_masked)
                await session.rollback()


async def send_weekly_digests():
    """Run every Monday at 08:00 UTC."""
    from api.models.threat_intel import DeviceToken
    from api.services.digest import generate_and_send_digest

    async with async_session_factory() as session:
        result = await session.execute(select(DeviceToken))
        tokens = result.scalars().all()
        for row in tokens:
            try:
                await generate_and_send_digest(row.device_token, session)
            except Exception:
                logger.exception("Digest error for token %s...", row.device_token[:8])


async def nightly_refresh():
    """Re-analyze all known apps and refresh tracker database."""
    logger.info("Starting nightly refresh")

    async with async_session_factory() as session:
        try:
            stats = await refresh_tracker_database(session)
            await session.commit()
            logger.info("Refreshed tracker database: %s", stats)
        except Exception:
            logger.exception("Failed to refresh tracker database")
            await session.rollback()

    async with async_session_factory() as session:
        result = await session.execute(select(AppProfile))
        profiles = result.scalars().all()

        for profile in profiles:
            try:
                await analyze_app(profile.bundle_id, session)
                await session.commit()
                logger.info("Refreshed: %s", profile.bundle_id)
            except Exception:
                logger.exception("Failed to refresh: %s", profile.bundle_id)
                await session.rollback()

    async with async_session_factory() as session:
        try:
            await compute_category_rankings(session)
            await session.commit()
            logger.info("Computed category peer rankings")
        except Exception:
            logger.exception("Failed to compute category rankings")
            await session.rollback()

    logger.info("Nightly refresh complete")
