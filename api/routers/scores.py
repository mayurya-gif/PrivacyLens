from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from api.database import get_db
from api.errors import AppNotFoundError
from api.models.app_profile import RiskScore as RiskScoreModel
from api.models.schemas import RiskScoreSchema
from api.services.analyzer import get_app_profile, get_score_history

router = APIRouter(prefix="/apps", tags=["scores"])


@router.get("/{bundle_id}/scores/history", response_model=list[RiskScoreSchema])
async def score_history(
    bundle_id: str,
    limit: int = Query(default=30, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    profile = await get_app_profile(bundle_id, db)
    if profile is None:
        raise AppNotFoundError(bundle_id)

    scores = await get_score_history(bundle_id, db, limit=limit)
    return [RiskScoreSchema.model_validate(s) for s in scores]


@router.get("/{bundle_id}/score", response_model=RiskScoreSchema)
async def get_score(bundle_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(RiskScoreModel)
        .where(RiskScoreModel.bundle_id == bundle_id)
        .order_by(RiskScoreModel.computed_at.desc())
        .limit(1)
    )
    score = result.scalar_one_or_none()
    if score is None:
        profile = await get_app_profile(bundle_id, db)
        if profile is None:
            raise AppNotFoundError(bundle_id)
        raise HTTPException(
            status_code=404,
            detail=f"App exists but has not been analyzed yet: {bundle_id}",
        )
    return RiskScoreSchema.model_validate(score)
