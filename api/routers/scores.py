from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from api.database import get_db
from api.models.app_profile import RiskScore as RiskScoreModel
from api.models.schemas import RiskScoreSchema
from api.services.analyzer import get_app_profile

router = APIRouter(prefix="/apps", tags=["scores"])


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
            raise HTTPException(status_code=404, detail=f"No score found for: {bundle_id}")
        raise HTTPException(
            status_code=404,
            detail=f"App exists but has not been analyzed yet: {bundle_id}",
        )
    return RiskScoreSchema.model_validate(score)
