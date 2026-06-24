from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from api.database import get_db
from api.services.health_score import compute_health_score

router = APIRouter(tags=["health"])


@router.post("/health-score")
async def get_health_score(
    bundle_ids: list[str],
    db: AsyncSession = Depends(get_db),
):
    """Aggregate privacy health score across a list of bundle IDs."""
    score = await compute_health_score(bundle_ids, db)
    if score is None:
        return {"error": "No scored apps found"}
    return {
        "score": score.score,
        "grade": score.grade,
        "appsScanned": score.apps_scanned,
        "criticalApps": score.critical_apps,
        "topRisk": score.top_risk,
        "improvementTip": score.improvement_tip,
        "collectionAvg": score.collection_avg,
        "sharingAvg": score.sharing_avg,
        "consistencyAvg": score.consistency_avg,
    }
