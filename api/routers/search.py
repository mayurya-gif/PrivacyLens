from fastapi import APIRouter, Query, Request

from api.config import settings
from api.middleware.rate_limit import limiter
from api.models.schemas import SearchResultSchema
from api.services.appstore import search_apps

router = APIRouter(prefix="/search", tags=["search"])


@router.get("", response_model=list[SearchResultSchema])
@limiter.limit(settings.rate_limit_search)
async def search(request: Request, q: str = Query(..., min_length=1, max_length=200)):
    results = await search_apps(q)
    return [SearchResultSchema.model_validate(r) for r in results]
