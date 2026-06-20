from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from api.database import get_db
from api.models.app_profile import TrackerEntry
from api.services.tracker_db import refresh_tracker_database

router = APIRouter(prefix="/trackers", tags=["trackers"])


class TrackerRefreshResponse(BaseModel):
    exodus_created: int
    ddg_app_created: int
    ddg_web_created: int
    total_created: int
    total_trackers: int


@router.post("/refresh", response_model=TrackerRefreshResponse)
async def refresh_trackers(db: AsyncSession = Depends(get_db)):
    """Reload tracker database from Exodus and DuckDuckGo sources."""
    stats = await refresh_tracker_database(db)
    count_result = await db.execute(select(func.count()).select_from(TrackerEntry))
    total = count_result.scalar() or 0
    return TrackerRefreshResponse(
        **stats,
        total_trackers=total,
    )


@router.get("/stats")
async def tracker_stats(db: AsyncSession = Depends(get_db)):
    count_result = await db.execute(select(func.count()).select_from(TrackerEntry))
    total = count_result.scalar() or 0
    return {"total_trackers": total}
