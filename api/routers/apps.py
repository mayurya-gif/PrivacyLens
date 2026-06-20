from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from api.database import get_db
from api.models.schemas import AppProfileSchema
from api.services.analyzer import analyze_app, get_app_profile

router = APIRouter(prefix="/apps", tags=["apps"])


class AnalyzeBody(BaseModel):
    bundle_id: str = Field(alias="bundleId")

    model_config = {"populate_by_name": True}


@router.get("/{bundle_id}", response_model=AppProfileSchema)
async def get_app(bundle_id: str, db: AsyncSession = Depends(get_db)):
    profile = await get_app_profile(bundle_id, db)
    if profile is None:
        raise HTTPException(status_code=404, detail=f"App not found: {bundle_id}")
    return profile


@router.post("/analyze", response_model=AppProfileSchema)
async def analyze(body: AnalyzeBody, db: AsyncSession = Depends(get_db)):
    try:
        return await analyze_app(body.bundle_id, db)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
