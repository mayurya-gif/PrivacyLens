from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from api.config import settings
from api.database import get_db
from api.errors import AnalysisError, AppNotFoundError
from api.middleware.rate_limit import limiter
from api.models.schemas import AnalysisStatusSchema, AppProfileSchema
from api.services.analyzer import get_app_profile, schedule_background_finalize, start_app_analysis
from api.services.queue import get_analysis_job_status

router = APIRouter(prefix="/apps", tags=["apps"])


class AnalyzeBody(BaseModel):
    bundle_id: str = Field(alias="bundleId")

    model_config = {"populate_by_name": True}


@router.get("/{bundle_id}", response_model=AppProfileSchema)
async def get_app(bundle_id: str, db: AsyncSession = Depends(get_db)):
    profile = await get_app_profile(bundle_id, db)
    if profile is None:
        raise AppNotFoundError(bundle_id)
    return profile


@router.get("/{bundle_id}/status", response_model=AnalysisStatusSchema)
async def get_analysis_status(bundle_id: str, db: AsyncSession = Depends(get_db)):
    profile = await get_app_profile(bundle_id, db)
    if profile is None:
        raise AppNotFoundError(bundle_id)

    job_status = get_analysis_job_status(bundle_id)
    if job_status:
        return AnalysisStatusSchema(
            bundle_id=bundle_id,
            job_id=job_status.get("jobId"),
            status=job_status.get("status", "unknown"),
            error=job_status.get("error"),
        )

    return AnalysisStatusSchema(
        bundle_id=bundle_id,
        job_id=profile.job_id,
        status=profile.analysis_status,
    )


@router.post("/analyze", response_model=AppProfileSchema)
@limiter.limit(settings.rate_limit_analyze)
async def analyze(
    request: Request,
    body: AnalyzeBody,
    sync: bool = Query(default=False, description="Run full analysis inline (skip job queue)"),
    db: AsyncSession = Depends(get_db),
):
    try:
        profile, defer_finalize = await start_app_analysis(body.bundle_id, db, sync=sync)
        if defer_finalize:
            await db.commit()
            await schedule_background_finalize(body.bundle_id)
        return profile
    except ValueError as e:
        msg = str(e)
        if msg.startswith("App not found"):
            raise AppNotFoundError(body.bundle_id) from e
        raise AnalysisError(msg) from e
