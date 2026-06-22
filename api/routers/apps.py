from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from api.config import settings
from api.database import get_db
from api.errors import AnalysisError, AppNotFoundError
from api.middleware.rate_limit import limiter
from api.models.schemas import (
    AnalysisStatusSchema,
    AnalyzedAppsListSchema,
    AppProfileSchema,
    PeerComparisonSchema,
    PolicyChangeSchema,
    SignalGroupSchema,
    VaguenessScoreSchema,
)
from api.models.app_profile import AppProfile, NutritionLabel, PolicySignal, RiskScore, SdkMatch
from api.models.vagueness import VaguenessScore as VaguenessScoreModel
from api.services.vagueness_persistence import ensure_vagueness_score
from api.models.expansion import RemovalProfile, UserWatchlist
from api.models.threat_intel import AppSignal
from api.services.analyzer import (
    get_app_profile,
    list_analyzed_apps,
    reanalyze_app,
    schedule_background_finalize,
    start_app_analysis,
)
from api.services.change_monitor import get_policy_changes
from api.services.family_scanner import detect_family_signals
from api.services.peer_comparison import get_peer_summary
from api.services.queue import get_analysis_job_status
from api.services.recommendations import generate_recommendations
from api.services.threat_intel_queries import get_grouped_app_signals

router = APIRouter(prefix="/apps", tags=["apps"])


class AnalyzeBody(BaseModel):
    bundle_id: str = Field(alias="bundleId")

    model_config = {"populate_by_name": True}


class WatchlistBody(BaseModel):
    bundle_id: str = Field(alias="bundleId")
    device_token: str = Field(alias="deviceToken")

    model_config = {"populate_by_name": True}


class RemovalStartBody(BaseModel):
    device_token: str = Field(alias="deviceToken")
    first_name: str = Field(alias="firstName")
    last_name: str = Field(alias="lastName")
    city: str
    state: str
    birth_year: int = Field(alias="birthYear")

    model_config = {"populate_by_name": True}


@router.get("", response_model=AnalyzedAppsListSchema)
async def get_analyzed_apps(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    apps, total = await list_analyzed_apps(db, limit=limit, offset=offset)
    return AnalyzedAppsListSchema(apps=apps, total=total)


@router.post("/watchlist/add")
async def add_to_watchlist(body: WatchlistBody, db: AsyncSession = Depends(get_db)):
    stmt = (
        insert(UserWatchlist)
        .values(device_token=body.device_token, bundle_id=body.bundle_id)
        .on_conflict_do_nothing()
    )
    await db.execute(stmt)
    await db.commit()
    return {"status": "added"}


@router.delete("/watchlist/remove")
async def remove_from_watchlist(
    bundle_id: str = Query(alias="bundleId"),
    device_token: str = Query(alias="deviceToken"),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(UserWatchlist).where(
            UserWatchlist.device_token == device_token,
            UserWatchlist.bundle_id == bundle_id,
        )
    )
    row = result.scalar_one_or_none()
    if row:
        await db.delete(row)
        await db.commit()
    return {"status": "removed"}


@router.post("/removal/start")
async def start_data_removal(body: RemovalStartBody, db: AsyncSession = Depends(get_db)):
    from api.services.data_removal import create_removal_profile

    profile = await create_removal_profile(
        body.first_name, body.last_name, body.city, body.state, body.birth_year
    )
    external_id = profile.get("id")
    db.add(
        RemovalProfile(
            device_token=body.device_token,
            external_profile_id=str(external_id) if external_id else None,
            provider="onerep",
            status="scanning" if external_id else "unconfigured",
        )
    )
    await db.commit()
    return {"status": "scanning" if external_id else "unconfigured", "profileId": external_id}


@router.get("/removal/status")
async def get_removal_status_route(
    device_token: str = Query(alias="deviceToken"),
    db: AsyncSession = Depends(get_db),
):
    from api.services.data_removal import get_removal_status

    result = await db.execute(
        select(RemovalProfile)
        .where(RemovalProfile.device_token == device_token)
        .order_by(RemovalProfile.created_at.desc())
        .limit(1)
    )
    row = result.scalar_one_or_none()
    if not row:
        return {"status": "not_started"}
    status = await get_removal_status(row.external_profile_id or "")
    return {
        "status": row.status,
        "sitesFound": status.get("total_found", 0),
        "sitesRemoved": status.get("total_removed", 0),
        "provider": row.provider,
    }


@router.get("/{bundle_id}/signals", response_model=SignalGroupSchema)
async def get_app_signals(bundle_id: str, db: AsyncSession = Depends(get_db)):
    profile = await get_app_profile(bundle_id, db)
    if profile is None:
        raise AppNotFoundError(bundle_id)
    grouped = await get_grouped_app_signals(bundle_id, db)
    return SignalGroupSchema(**grouped)


@router.get("/{bundle_id}/changes", response_model=list[PolicyChangeSchema])
async def get_policy_changes_route(bundle_id: str, db: AsyncSession = Depends(get_db)):
    profile = await get_app_profile(bundle_id, db)
    if profile is None:
        raise AppNotFoundError(bundle_id)
    changes = await get_policy_changes(bundle_id, db)
    return [PolicyChangeSchema.model_validate(c) for c in changes]


@router.get("/{bundle_id}/peers", response_model=PeerComparisonSchema | None)
async def get_peer_comparison(bundle_id: str, db: AsyncSession = Depends(get_db)):
    profile = await get_app_profile(bundle_id, db)
    if profile is None:
        raise AppNotFoundError(bundle_id)
    return await get_peer_summary(bundle_id, db)


@router.get("/{bundle_id}/recommendations")
async def get_recommendations(bundle_id: str, db: AsyncSession = Depends(get_db)):
    profile = await get_app_profile(bundle_id, db)
    if profile is None:
        raise AppNotFoundError(bundle_id)

    signals_result = await db.execute(
        select(AppSignal.signal_key).where(
            AppSignal.bundle_id == bundle_id,
            AppSignal.fired.is_(True),
        )
    )
    fired = [row[0] for row in signals_result.all()]

    label_result = await db.execute(
        select(NutritionLabel)
        .where(NutritionLabel.bundle_id == bundle_id)
        .order_by(NutritionLabel.fetched_at.desc())
        .limit(1)
    )
    label = label_result.scalar_one_or_none()

    score_result = await db.execute(
        select(RiskScore)
        .where(RiskScore.bundle_id == bundle_id)
        .order_by(RiskScore.computed_at.desc())
        .limit(1)
    )
    score = score_result.scalar_one_or_none()

    app_result = await db.execute(select(AppProfile.category).where(AppProfile.bundle_id == bundle_id))
    category = app_result.scalar_one_or_none()

    recs = generate_recommendations(
        fired_signals=fired,
        data_types=label.data_types if label else {},
        category=category,
        sells_data=bool(score.sells_data) if score else False,
    )
    return [
        {
            "actionType": r.action_type,
            "title": r.title,
            "description": r.description,
            "settingsKey": r.settings_key,
            "alternativeApp": (
                {
                    "name": r.alternative_app["name"],
                    "bundleId": r.alternative_app["bundle_id"],
                    "reason": r.alternative_app["reason"],
                }
                if r.alternative_app
                else None
            ),
            "priority": r.priority,
        }
        for r in recs
    ]


@router.get("/{bundle_id}/family-scan")
async def family_safety_scan(bundle_id: str, db: AsyncSession = Depends(get_db)):
    profile = await get_app_profile(bundle_id, db)
    if profile is None:
        raise AppNotFoundError(bundle_id)

    policy_result = await db.execute(
        select(PolicySignal)
        .where(PolicySignal.bundle_id == bundle_id)
        .order_by(PolicySignal.analyzed_at.desc())
        .limit(1)
    )
    policy = policy_result.scalar_one_or_none()

    label_result = await db.execute(
        select(NutritionLabel)
        .where(NutritionLabel.bundle_id == bundle_id)
        .order_by(NutritionLabel.fetched_at.desc())
        .limit(1)
    )
    label = label_result.scalar_one_or_none()

    sdks_result = await db.execute(select(SdkMatch.sdk_name).where(SdkMatch.bundle_id == bundle_id))
    sdk_names = [row[0] for row in sdks_result.all() if row[0]]

    family_signals = detect_family_signals(
        policy_text=policy.raw_policy_text if policy and policy.raw_policy_text else "",
        nutrition_label={
            "data_types": label.data_types if label else {},
            "is_tracking": label.is_tracking if label else False,
        },
        sdk_names=sdk_names,
    )

    return [
        {"signalKey": s.signal_key, "fired": s.fired, "evidence": s.evidence}
        for s in family_signals
        if s.fired
    ]


@router.get("/{bundle_id}/vagueness", response_model=VaguenessScoreSchema)
async def get_vagueness_score(bundle_id: str, db: AsyncSession = Depends(get_db)):
    """Return the vagueness (policy clarity) score for an app."""
    result = await db.execute(
        select(VaguenessScoreModel)
        .where(VaguenessScoreModel.bundle_id == bundle_id)
        .order_by(VaguenessScoreModel.computed_at.desc())
        .limit(1)
    )
    row = result.scalar_one_or_none()
    if row is None:
        row = await ensure_vagueness_score(bundle_id, db)
    if row is None:
        raise HTTPException(status_code=404, detail="No vagueness score computed yet.")
    return VaguenessScoreSchema.model_validate(row)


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


@router.post("/{bundle_id}/reanalyze", response_model=AppProfileSchema)
@limiter.limit(settings.rate_limit_analyze)
async def reanalyze(
    request: Request,
    bundle_id: str,
    sync: bool = Query(default=False, description="Run full analysis inline (skip job queue)"),
    db: AsyncSession = Depends(get_db),
):
    try:
        profile, defer_finalize = await reanalyze_app(bundle_id, db, sync=sync)
        if defer_finalize:
            await db.commit()
            await schedule_background_finalize(bundle_id)
        return profile
    except ValueError as e:
        msg = str(e)
        if msg.startswith("App not found"):
            raise AppNotFoundError(bundle_id) from e
        raise AnalysisError(msg) from e
