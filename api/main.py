import logging
from contextlib import asynccontextmanager

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.config import settings
from api.database import async_session_factory
from api.jobs.refresh import nightly_refresh
from api.routers import apps, scores, search

logger = logging.getLogger(__name__)
scheduler = AsyncIOScheduler()


@asynccontextmanager
async def lifespan(app: FastAPI):
    from sqlalchemy import func, select

    from api.models.app_profile import TrackerEntry
    from api.services.tracker_db import refresh_tracker_database

    async with async_session_factory() as session:
        count_result = await session.execute(select(func.count()).select_from(TrackerEntry))
        count = count_result.scalar() or 0
        if count == 0:
            try:
                loaded = await refresh_tracker_database(session)
                await session.commit()
                logger.info("Loaded %d trackers on startup", loaded)
            except Exception:
                logger.warning("Could not load tracker database on startup", exc_info=True)

    scheduler.add_job(nightly_refresh, "cron", hour=3, minute=0, id="nightly_refresh")
    scheduler.start()
    logger.info("PrivacyLens API started")
    yield
    scheduler.shutdown(wait=False)


app = FastAPI(
    title="PrivacyLens API",
    description="Privacy risk intelligence for iOS apps",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(search.router)
app.include_router(apps.router)
app.include_router(scores.router)


@app.get("/health")
async def health():
    return {"status": "ok", "version": "0.1.0"}

