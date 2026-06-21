import logging

from sqlalchemy import select

from api.database import async_session_factory
from api.models.app_profile import AppProfile
from api.services.analyzer import analyze_app
from api.services.peer_comparison import compute_category_rankings
from api.services.tracker_db import refresh_tracker_database

logger = logging.getLogger(__name__)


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
