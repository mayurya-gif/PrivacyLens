import logging
from contextlib import asynccontextmanager

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi.middleware import SlowAPIMiddleware

from api.config import settings
from api.database import async_session_factory
from api.errors import (
    AnalysisError,
    AppNotFoundError,
    analysis_error_handler,
    app_not_found_handler,
    unhandled_error_handler,
)
from api.health import get_health_status
from api.jobs.refresh import nightly_refresh, refresh_breach_monitoring, send_weekly_digests
from api.middleware.rate_limit import register_rate_limiting
from api.routers import apps, breaches, devices, health_score, retention, rights, scores, search, trackers, transparency

logger = logging.getLogger(__name__)
scheduler = AsyncIOScheduler()


@asynccontextmanager
async def lifespan(app: FastAPI):
    from sqlalchemy import func, select

    from api.models.app_profile import TrackerEntry
    from api.services.tracker_db import refresh_tracker_database

    try:
        async with async_session_factory() as session:
            count_result = await session.execute(select(func.count()).select_from(TrackerEntry))
            count = count_result.scalar() or 0
            if count == 0:
                try:
                    stats = await refresh_tracker_database(session)
                    await session.commit()
                    logger.info("Loaded trackers on startup: %s", stats)
                except Exception:
                    logger.warning("Could not load tracker database on startup", exc_info=True)

            from api.models.threat_intel import ThreatSignal

            sig_count = await session.execute(select(func.count()).select_from(ThreatSignal))
            if (sig_count.scalar() or 0) == 0:
                try:
                    from api.data.seed_signals import seed

                    await seed(session)
                    await session.commit()
                    logger.info("Seeded threat signal catalogue on startup")
                except Exception:
                    logger.warning("Could not seed threat signals on startup", exc_info=True)
    except Exception:
        logger.warning(
            "Database unavailable on startup — API running in degraded mode. "
            "Run: npm run dev:deps"
        )

    scheduler.add_job(nightly_refresh, "cron", hour=3, minute=0, id="nightly_refresh")
    scheduler.add_job(refresh_breach_monitoring, "cron", hour=4, minute=30, id="breach_refresh")
    scheduler.add_job(send_weekly_digests, "cron", day_of_week="mon", hour=8, id="weekly_digest")
    scheduler.start()
    logger.info("PrivacyLens API started (%s)", settings.environment)
    yield
    scheduler.shutdown(wait=False)


app = FastAPI(
    title="PrivacyLens API",
    description="Privacy risk intelligence for iOS apps",
    version=settings.app_version,
    lifespan=lifespan,
)

register_rate_limiting(app)
app.add_middleware(SlowAPIMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_exception_handler(AppNotFoundError, app_not_found_handler)
app.add_exception_handler(AnalysisError, analysis_error_handler)
app.add_exception_handler(Exception, unhandled_error_handler)

app.include_router(search.router)
app.include_router(apps.router)
app.include_router(breaches.router)
app.include_router(health_score.router)
app.include_router(rights.router)
app.include_router(devices.router)
app.include_router(scores.router)
app.include_router(trackers.router)
app.include_router(transparency.router)
app.include_router(retention.router)


@app.get("/health")
async def health():
    return await get_health_status()
