import asyncio
import logging
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from api.database import async_session_factory
from api.config import settings
from api.models.threat_intel import AppSignal
from api.models.app_profile import (
    AppProfile,
    Discrepancy,
    NutritionLabel,
    PolicySignal,
    RiskScore as RiskScoreModel,
    SdkMatch,
)
from api.models.schemas import AppProfileSchema, DataTypeItem
from api.services.analytics_sdks import list_analytics_sdks
from api.services.app_signals import save_app_signals
from api.services.appstore import fetch_app_metadata, fetch_nutrition_label
from api.services.change_monitor import snapshot_and_diff
from api.services.consistency import check_discrepancies, cross_reference_sdks
from api.services.policy_analyzer import extract_policy_signals
from api.services.policy_fetcher import resolve_policy_text
from api.services.push import send_push_notifications
from api.services.signal_catalog import load_signal_catalogue
from api.services.signal_detector import detect_signals
from api.services.queue import (
    enqueue_analysis,
    get_analysis_job_status,
    get_cached_job_id,
    clear_cached_job_id,
    redis_available,
    worker_available,
)
from api.services.scorer import (
    apply_grade_override,
    apply_vagueness_to_risk_score,
    build_score_breakdown,
    compute_score_from_signals,
    generate_verdict,
)
from api.services.vagueness_persistence import compute_and_save_vagueness_score

logger = logging.getLogger(__name__)


async def _upsert_profile_from_metadata(
    bundle_id: str, metadata: dict, db: AsyncSession
) -> AppProfile:
    result = await db.execute(select(AppProfile).where(AppProfile.bundle_id == bundle_id))
    profile = result.scalar_one_or_none()
    if profile is None:
        profile = AppProfile(bundle_id=bundle_id, app_name=metadata["app_name"])
        db.add(profile)

    profile.app_name = metadata["app_name"]
    profile.developer_name = metadata.get("developer_name")
    profile.app_store_url = metadata.get("app_store_url")
    profile.icon_url = metadata.get("icon_url")
    profile.category = metadata.get("category")
    profile.privacy_policy_url = metadata.get("privacy_policy_url")
    profile.apple_id = metadata.get("apple_id")
    await db.flush()
    return profile


async def _save_nutrition_label(
    bundle_id: str, nutrition: dict, db: AsyncSession
) -> NutritionLabel:
    old_labels = await db.execute(
        select(NutritionLabel).where(NutritionLabel.bundle_id == bundle_id)
    )
    for old in old_labels.scalars():
        await db.delete(old)

    row = NutritionLabel(
        bundle_id=bundle_id,
        data_types=nutrition.get("data_types"),
        is_tracking=nutrition.get("is_tracking"),
        tracking_domains=nutrition.get("tracking_domains"),
        declared_sdks=nutrition.get("declared_sdks"),
    )
    db.add(row)
    await db.flush()
    return row


async def _clear_analysis_results(bundle_id: str, db: AsyncSession) -> None:
    """Clear current analysis artifacts; risk score history is preserved."""
    for model in (PolicySignal, SdkMatch, Discrepancy, AppSignal):
        rows = await db.execute(select(model).where(model.bundle_id == bundle_id))
        for row in rows.scalars():
            await db.delete(row)


async def _load_latest_nutrition(bundle_id: str, db: AsyncSession) -> dict:
    label_result = await db.execute(
        select(NutritionLabel)
        .where(NutritionLabel.bundle_id == bundle_id)
        .order_by(NutritionLabel.fetched_at.desc())
        .limit(1)
    )
    label = label_result.scalar_one_or_none()
    if label is None:
        return _empty_nutrition()
    return {
        "data_types": label.data_types or {},
        "is_tracking": label.is_tracking or False,
        "tracking_domains": label.tracking_domains or [],
        "declared_sdks": label.declared_sdks or [],
    }


def _empty_nutrition() -> dict:
    return {
        "data_types": {},
        "is_tracking": False,
        "tracking_domains": [],
        "declared_sdks": [],
    }


async def bootstrap_app_analysis(bundle_id: str, db: AsyncSession) -> AppProfile:
    """
    Fast phase: fetch App Store metadata and nutrition label.
    Clears prior scores so clients poll for fresh results.
    """
    metadata = await fetch_app_metadata(bundle_id)
    if not metadata:
        raise ValueError(f"App not found: {bundle_id}")

    profile = await _upsert_profile_from_metadata(bundle_id, metadata, db)
    nutrition = await fetch_nutrition_label(metadata.get("apple_id", ""))
    await _save_nutrition_label(bundle_id, nutrition, db)
    await _clear_analysis_results(bundle_id, db)
    await db.flush()
    return profile


async def finalize_app_analysis(bundle_id: str, db: AsyncSession) -> AppProfile:
    """
    Slow phase: policy fetch, Claude NLP, SDK cross-ref, scoring.
    Intended to run in an RQ worker.
    """
    result = await db.execute(select(AppProfile).where(AppProfile.bundle_id == bundle_id))
    profile = result.scalar_one_or_none()
    if profile is None:
        raise ValueError(f"App not bootstrapped: {bundle_id}")

    nutrition = await _load_latest_nutrition(bundle_id, db)
    if nutrition == _empty_nutrition() and profile.apple_id:
        nutrition = await fetch_nutrition_label(profile.apple_id)
        await _save_nutrition_label(bundle_id, nutrition, db)

    metadata = await fetch_app_metadata(bundle_id)
    if metadata and metadata.get("privacy_policy_url"):
        profile.privacy_policy_url = metadata["privacy_policy_url"]

    policy_text, resolved_url = await resolve_policy_text(
        profile.privacy_policy_url,
        profile.apple_id,
        metadata.get("seller_url") if metadata else None,
    )
    if resolved_url:
        profile.privacy_policy_url = resolved_url

    policy_signals = await extract_policy_signals(policy_text or "")
    policy_signals["raw_policy_text"] = policy_text or ""

    v_score = None
    if policy_text and policy_text.strip():
        v_score = await compute_and_save_vagueness_score(
            bundle_id,
            profile.app_name,
            policy_text,
            db,
        )

    old_signals = await db.execute(
        select(PolicySignal).where(PolicySignal.bundle_id == bundle_id)
    )
    for old in old_signals.scalars():
        await db.delete(old)

    db.add(
        PolicySignal(
            bundle_id=bundle_id,
            sells_data=policy_signals.get("sells_data"),
            named_third_parties=policy_signals.get("named_third_parties"),
            retention_period=policy_signals.get("retention_period"),
            has_opt_out=policy_signals.get("has_opt_out"),
            transfers_internationally=policy_signals.get("transfers_internationally"),
            has_transfer_safeguards=policy_signals.get("has_transfer_safeguards"),
            collects_children_data=policy_signals.get("collects_children_data"),
            declared_tracking_domains=policy_signals.get("declared_tracking_domains"),
            red_flags=policy_signals.get("red_flags"),
            raw_policy_text=policy_text,
        )
    )

    sdk_match_dicts = await cross_reference_sdks(
        nutrition.get("declared_sdks") or [],
        db,
        tracking_domains=nutrition.get("tracking_domains"),
    )

    old_sdks = await db.execute(select(SdkMatch).where(SdkMatch.bundle_id == bundle_id))
    for old in old_sdks.scalars():
        await db.delete(old)
    for match in sdk_match_dicts:
        db.add(SdkMatch(bundle_id=bundle_id, **match))

    discrepancy_dicts = await check_discrepancies(
        nutrition, policy_signals, sdk_match_dicts
    )

    old_disc = await db.execute(select(Discrepancy).where(Discrepancy.bundle_id == bundle_id))
    for old in old_disc.scalars():
        await db.delete(old)
    for disc in discrepancy_dicts:
        db.add(Discrepancy(bundle_id=bundle_id, **disc))

    nutrition["declared_sdks"] = nutrition.get("declared_sdks") or []
    signal_results = detect_signals(
        nutrition,
        policy_signals,
        sdk_match_dicts,
        declared_sdks=nutrition.get("declared_sdks"),
    )
    catalogue = await load_signal_catalogue(db)
    await save_app_signals(bundle_id, signal_results, db)

    score = compute_score_from_signals(signal_results, catalogue, sdk_match_dicts)
    if v_score is not None:
        score = apply_vagueness_to_risk_score(score, v_score)

    computed_grade = score.overall_grade
    final_grade, override_reason = apply_grade_override(
        computed_grade,
        score.fired_signals or [],
    )
    score.overall_grade = final_grade
    tier_counts = {
        "critical": score.critical_count,
        "high": score.high_count,
        "medium": score.medium_count,
        "info": score.info_count,
    }
    score.verdict = generate_verdict(
        final_grade,
        score.sells_data,
        tier_counts,
        score.fired_signals or [],
    )

    db.add(
        RiskScoreModel(
            bundle_id=bundle_id,
            overall_grade=score.overall_grade,
            overall_score=score.overall_score,
            collection_score=score.collection_score,
            sharing_score=score.sharing_score,
            consistency_score=score.consistency_score,
            high_risk_sdks=score.high_risk_sdks,
            sells_data=score.sells_data,
            verdict=score.verdict,
            critical_count=score.critical_count,
            high_count=score.high_count,
            medium_count=score.medium_count,
            info_count=score.info_count,
            fired_signals=score.fired_signals,
            model_version="v2.0",
            computed_grade=computed_grade,
            override_reason=override_reason,
        )
    )

    changes = await snapshot_and_diff(
        bundle_id,
        policy_text or "",
        signal_results,
        score.overall_grade,
        db,
    )

    if changes:
        from api.models.threat_intel import DeviceToken

        critical_changes = [c for c in changes if c["severity"] in ("critical", "high")]
        if critical_changes:
            token_rows = await db.execute(select(DeviceToken.device_token))
            tokens = [row[0] for row in token_rows.all()]
            for change in critical_changes:
                await send_push_notifications(
                    tokens=tokens,
                    title="Privacy alert",
                    body=change["description"],
                    bundle_id=bundle_id,
                )

    profile.last_analyzed_at = datetime.now(UTC).replace(tzinfo=None)
    await db.flush()
    return profile


async def analyze_app(bundle_id: str, db: AsyncSession) -> AppProfileSchema:
    """Full synchronous analysis pipeline."""
    await bootstrap_app_analysis(bundle_id, db)
    await finalize_app_analysis(bundle_id, db)
    result = await db.execute(select(AppProfile).where(AppProfile.bundle_id == bundle_id))
    profile = result.scalar_one()
    return await build_profile_response(profile, db)


async def schedule_background_finalize(bundle_id: str) -> None:
    """Run finalize in-process after the current request commits bootstrap data."""
    asyncio.create_task(run_background_finalize(bundle_id))


async def run_background_finalize(bundle_id: str) -> None:
    """Run finalize phase in-process when no RQ worker is available."""
    async with async_session_factory() as session:
        try:
            await finalize_app_analysis(bundle_id, session)
            await session.commit()
            clear_cached_job_id(bundle_id)
            logger.info("Background analysis complete: %s", bundle_id)
        except Exception:
            await session.rollback()
            logger.exception("Background analysis failed: %s", bundle_id)
            raise


async def start_app_analysis(
    bundle_id: str, db: AsyncSession, *, sync: bool = False
) -> tuple[AppProfileSchema, bool]:
    """
    Bootstrap analysis and schedule finalize.
    Returns (profile, defer_finalize) where defer_finalize means the caller
    should run finalize via FastAPI BackgroundTasks.
    """
    profile = await bootstrap_app_analysis(bundle_id, db)
    job_id = None
    defer_finalize = False

    if sync:
        await finalize_app_analysis(bundle_id, db)
    elif settings.environment == "development":
        # Avoid RQ fork crashes on macOS during local development.
        clear_cached_job_id(bundle_id)
        defer_finalize = True
    elif redis_available() and worker_available():
        job_id = enqueue_analysis(bundle_id)
    else:
        clear_cached_job_id(bundle_id)
        defer_finalize = True

    response = await build_profile_response(profile, db, job_id=job_id)
    if defer_finalize or job_id:
        response.analysis_status = "pending"
    return response, defer_finalize


async def get_app_profile(bundle_id: str, db: AsyncSession) -> AppProfileSchema | None:
    result = await db.execute(select(AppProfile).where(AppProfile.bundle_id == bundle_id))
    profile = result.scalar_one_or_none()
    if profile is None:
        return None
    job_id = get_cached_job_id(bundle_id)
    return await build_profile_response(profile, db, job_id=job_id)


async def list_analyzed_apps(
    db: AsyncSession,
    *,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list["AnalyzedAppSummarySchema"], int]:
    """Return apps with at least one completed analysis, newest first."""
    from sqlalchemy import func

    from api.models.schemas import AnalyzedAppSummarySchema

    count_result = await db.execute(
        select(func.count())
        .select_from(AppProfile)
        .where(AppProfile.last_analyzed_at.isnot(None))
    )
    total = count_result.scalar() or 0

    result = await db.execute(
        select(AppProfile)
        .where(AppProfile.last_analyzed_at.isnot(None))
        .order_by(AppProfile.last_analyzed_at.desc())
        .limit(limit)
        .offset(offset)
    )
    profiles = result.scalars().all()

    summaries: list[AnalyzedAppSummarySchema] = []
    for profile in profiles:
        score_result = await db.execute(
            select(RiskScoreModel)
            .where(RiskScoreModel.bundle_id == profile.bundle_id)
            .order_by(RiskScoreModel.computed_at.desc())
            .limit(1)
        )
        score = score_result.scalar_one_or_none()
        job_id = get_cached_job_id(profile.bundle_id)
        analysis_status = _resolve_analysis_status(
            profile.bundle_id, score is not None, job_id
        )
        summaries.append(
            AnalyzedAppSummarySchema(
                bundle_id=profile.bundle_id,
                app_name=profile.app_name,
                developer_name=profile.developer_name,
                icon_url=profile.icon_url,
                category=profile.category,
                last_analyzed_at=profile.last_analyzed_at,
                overall_grade=score.overall_grade if score else None,
                overall_score=score.overall_score if score else None,
                analysis_status=analysis_status,
            )
        )

    return summaries, total


async def reanalyze_app(
    bundle_id: str, db: AsyncSession, *, sync: bool = False
) -> tuple[AppProfileSchema, bool]:
    """Re-run analysis for an app already in the database."""
    result = await db.execute(select(AppProfile).where(AppProfile.bundle_id == bundle_id))
    if result.scalar_one_or_none() is None:
        raise ValueError(f"App not found: {bundle_id}")
    return await start_app_analysis(bundle_id, db, sync=sync)


async def get_score_history(
    bundle_id: str, db: AsyncSession, *, limit: int = 30
) -> list[RiskScoreModel]:
    result = await db.execute(
        select(RiskScoreModel)
        .where(RiskScoreModel.bundle_id == bundle_id)
        .order_by(RiskScoreModel.computed_at.asc())
        .limit(limit)
    )
    return list(result.scalars().all())


def _resolve_analysis_status(bundle_id: str, has_score: bool, job_id: str | None) -> str:
    if has_score:
        return "complete"

    job_status = get_analysis_job_status(bundle_id)
    if job_status:
        rq_status = job_status.get("status")
        if rq_status in ("queued", "deferred"):
            return "pending"
        if rq_status == "started":
            return "processing"
        if rq_status == "failed":
            return "failed"

    if job_id:
        return "pending"
    return "pending"


async def build_profile_response(
    profile: AppProfile,
    db: AsyncSession,
    *,
    job_id: str | None = None,
) -> AppProfileSchema:
    bundle_id = profile.bundle_id
    job_id = job_id or get_cached_job_id(bundle_id)

    score_result = await db.execute(
        select(RiskScoreModel)
        .where(RiskScoreModel.bundle_id == bundle_id)
        .order_by(RiskScoreModel.computed_at.desc())
        .limit(1)
    )
    score = score_result.scalar_one_or_none()

    signal_result = await db.execute(
        select(PolicySignal)
        .where(PolicySignal.bundle_id == bundle_id)
        .order_by(PolicySignal.analyzed_at.desc())
        .limit(1)
    )
    signals = signal_result.scalar_one_or_none()

    sdk_result = await db.execute(select(SdkMatch).where(SdkMatch.bundle_id == bundle_id))
    sdks = sdk_result.scalars().all()

    disc_result = await db.execute(select(Discrepancy).where(Discrepancy.bundle_id == bundle_id))
    discs = disc_result.scalars().all()

    label_result = await db.execute(
        select(NutritionLabel)
        .where(NutritionLabel.bundle_id == bundle_id)
        .order_by(NutritionLabel.fetched_at.desc())
        .limit(1)
    )
    label = label_result.scalar_one_or_none()

    data_types = []
    if label and label.data_types:
        for name, linkage in label.data_types.items():
            data_types.append(
                DataTypeItem(name=name.replace("_", " ").title(), linked=linkage == "linked")
            )

    from api.models.schemas import (
        DiscrepancySchema,
        PolicySignalsSchema,
        RiskScoreSchema,
        SdkMatchSchema,
    )
    from api.models.threat_intel import AppSignal
    from api.services.signal_catalog import load_signal_catalogue
    from api.services.signal_detector import SignalResult

    analysis_status = _resolve_analysis_status(bundle_id, score is not None, job_id)

    score_breakdown = None
    if score:
        app_sig_result = await db.execute(
            select(AppSignal).where(AppSignal.bundle_id == bundle_id, AppSignal.fired.is_(True))
        )
        app_sigs = app_sig_result.scalars().all()
        if app_sigs:
            catalogue = await load_signal_catalogue(db)
            signal_results = [
                SignalResult(
                    signal_key=s.signal_key,
                    fired=s.fired,
                    evidence=s.evidence,
                )
                for s in app_sigs
            ]
            score_breakdown = build_score_breakdown(signal_results, catalogue)

    sdk_match_dicts = [
        {
            "sdk_name": s.sdk_name,
            "tracker_category": s.tracker_category,
            "risk_level": s.risk_level,
            "data_shared_with": s.data_shared_with,
        }
        for s in sdks
    ]
    declared_sdks = (label.declared_sdks if label else None) or []
    analytics_sdk_dicts = list_analytics_sdks(sdk_match_dicts, declared_sdks)

    return AppProfileSchema(
        bundle_id=profile.bundle_id,
        app_name=profile.app_name,
        developer_name=profile.developer_name,
        app_store_url=profile.app_store_url,
        icon_url=profile.icon_url,
        category=profile.category,
        privacy_policy_url=profile.privacy_policy_url,
        last_analyzed_at=profile.last_analyzed_at,
        risk_score=RiskScoreSchema.model_validate(score) if score else None,
        policy_signals=PolicySignalsSchema.model_validate(signals) if signals else None,
        sdk_matches=[SdkMatchSchema.model_validate(s) for s in sdks],
        analytics_sdks=[SdkMatchSchema.model_validate(s) for s in analytics_sdk_dicts],
        discrepancies=[DiscrepancySchema.model_validate(d) for d in discs],
        data_types=data_types,
        score_breakdown=score_breakdown,
        analysis_status=analysis_status,
        job_id=job_id,
    )
