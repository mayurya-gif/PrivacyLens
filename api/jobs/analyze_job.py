import asyncio
import logging

from api.database import async_session_factory
from api.services.analyzer import finalize_app_analysis

logger = logging.getLogger(__name__)


def run_analysis_job(bundle_id: str) -> None:
    """RQ worker entrypoint — runs policy NLP and scoring asynchronously."""
    asyncio.run(_run_analysis_job(bundle_id))


async def _run_analysis_job(bundle_id: str) -> None:
    async with async_session_factory() as session:
        try:
            await finalize_app_analysis(bundle_id, session)
            await session.commit()
            logger.info("Analysis job complete: %s", bundle_id)
        except Exception:
            await session.rollback()
            logger.exception("Analysis job failed: %s", bundle_id)
            raise
