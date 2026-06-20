from fastapi import APIRouter, Query

from api.models.schemas import SearchResultSchema
from api.services.appstore import search_apps

router = APIRouter(prefix="/search", tags=["search"])


@router.get("", response_model=list[SearchResultSchema])
async def search(q: str = Query(..., min_length=1, max_length=200)):
    results = await search_apps(q)
    return [SearchResultSchema.model_validate(r) for r in results]
