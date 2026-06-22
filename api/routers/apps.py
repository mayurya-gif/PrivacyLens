import os

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field
from sqlalchemy import select, text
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


@router.post("/admin/rescore-all")
async def trigger_rescore(
    dry_run: bool = False,
    db: AsyncSession = Depends(get_db),
):
    """
    Trigger a full re-score of all apps under Model v2.0.
    Set dry_run=true to preview changes without writing to DB.
    """
    os.environ["DRY_RUN"] = "true" if dry_run else "false"

    from api.jobs.rescore_all import rescore_all

    summary = await rescore_all(db)
    return summary


@router.get("/{bundle_id}/archived-grade")
async def get_archived_grade(bundle_id: str, db: AsyncSession = Depends(get_db)):
    """Return the v1.0 grade for comparison in the grade-changed banner."""
    result = await db.execute(
        text(
            """
            SELECT overall_grade FROM risk_scores_archive
            WHERE bundle_id = :b AND model_version = 'v1.0'
            ORDER BY archived_at DESC LIMIT 1
            """
        ),
        {"b": bundle_id},
    )
    row = result.first()
    if not row:
        return {"grade": None}
    return {"grade": row[0]}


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


# Phase 23A — score breakdown route
@router.get("/{bundle_id}/score-breakdown")
async def get_score_breakdown(bundle_id: str, db: AsyncSession = Depends(get_db)):
    """
    Returns a structured breakdown of every component that contributed
    to this app's current grade. Used by the iOS Score Breakdown Panel.
    All values are sourced from stored data — no re-computation.
    """
    score_result = await db.execute(
        text(
            """
            SELECT rs.*, ap.app_name, ap.category
            FROM risk_scores rs
            JOIN app_profiles ap ON ap.bundle_id = rs.bundle_id
            WHERE rs.bundle_id = :b
            ORDER BY rs.computed_at DESC LIMIT 1
            """
        ),
        {"b": bundle_id},
    )
    score = score_result.mappings().first()
    if not score:
        raise HTTPException(status_code=404, detail="No score found")

    label_result = await db.execute(
        text(
            """
            SELECT data_types, is_tracking, tracking_domains, declared_sdks, fetched_at
            FROM nutrition_labels WHERE bundle_id = :b
            ORDER BY fetched_at DESC LIMIT 1
            """
        ),
        {"b": bundle_id},
    )
    label = label_result.mappings().first()

    vagueness_result = await db.execute(
        text(
            """
            SELECT overall_score, grade, modality_density, condition_density,
                   generalization_density, quantifier_density, specificity_score,
                   flesch_kincaid_grade, word_count, sentence_count, flagged_sentences
            FROM vagueness_scores WHERE bundle_id = :b
            ORDER BY computed_at DESC LIMIT 1
            """
        ),
        {"b": bundle_id},
    )
    vagueness = vagueness_result.mappings().first()

    signals_result = await db.execute(
        text(
            """
            SELECT as_.signal_key, as_.evidence, ts.tier, ts.title,
                   ts.arc, ts.score_penalty, ts.source
            FROM app_signals as_
            JOIN threat_signals ts ON ts.signal_key = as_.signal_key
            WHERE as_.bundle_id = :b AND as_.fired = TRUE
            ORDER BY ts.score_penalty DESC
            """
        ),
        {"b": bundle_id},
    )
    signals = signals_result.mappings().all()

    arc_signals: dict = {"collection": [], "sharing": [], "consistency": []}
    for sig in signals:
        arc = sig["arc"]
        if arc in arc_signals and len(arc_signals[arc]) < 3:
            arc_signals[arc].append(
                {
                    "signalKey": sig["signal_key"],
                    "title": sig["title"],
                    "tier": sig["tier"],
                    "penalty": sig["score_penalty"],
                    "evidence": sig["evidence"],
                    "source": sig["source"],
                }
            )

    computed_grade = score.get("computed_grade")
    overall_grade = score["overall_grade"]
    was_overridden = computed_grade is not None and computed_grade != overall_grade

    return {
        "bundleId": bundle_id,
        "appName": score["app_name"],
        "overallGrade": overall_grade,
        "computedGrade": computed_grade,
        "overrideReason": score.get("override_reason"),
        "wasOverridden": was_overridden,
        "modelVersion": score.get("model_version"),
        "computedAt": score["computed_at"].isoformat(),
        "arcs": {
            "collection": {
                "score": round(score["collection_score"] * 100),
                "weightPct": 40,
                "label": "Data collection breadth",
                "description": (
                    "How many sensitive data types this app declares collecting "
                    "in its App Store nutrition label, weighted by sensitivity."
                ),
                "topSignals": arc_signals["collection"],
                "dataTypes": dict(label["data_types"] or {}) if label else {},
                "isTracking": bool(label["is_tracking"]) if label else False,
            },
            "sharing": {
                "score": round(score["sharing_score"] * 100),
                "weightPct": 40,
                "label": "Third-party sharing",
                "description": (
                    "Whether the app embeds known advertising or tracking SDKs "
                    "and how many named companies receive your data."
                ),
                "topSignals": arc_signals["sharing"],
                "sdkCount": len(label["declared_sdks"] or []) if label else 0,
            },
            "clarity": {
                "score": round(score["consistency_score"] * 100),
                "weightPct": 20,
                "label": "Policy clarity",
                "description": (
                    "How clearly and specifically the privacy policy describes "
                    "data practices, based on vagueness language analysis."
                ),
                "topSignals": arc_signals["consistency"],
                "vaguenessDetail": {
                    "modalityDensity": vagueness["modality_density"] if vagueness else None,
                    "conditionDensity": vagueness["condition_density"] if vagueness else None,
                    "specificityScore": vagueness["specificity_score"] if vagueness else None,
                    "readingGrade": vagueness["flesch_kincaid_grade"] if vagueness else None,
                    "wordCount": vagueness["word_count"] if vagueness else None,
                }
                if vagueness
                else None,
            },
        },
    }


# Phase 23B — evidence trail route
@router.get("/{bundle_id}/evidence-trail")
async def get_evidence_trail(bundle_id: str, db: AsyncSession = Depends(get_db)):
    """
    Returns every fired signal with its complete evidence chain:
    exact source document, date accessed, and the specific
    text or data field that triggered the signal.
    """
    rows_result = await db.execute(
        text(
            """
            SELECT
                as_.signal_key,
                as_.evidence,
                as_.detected_at,
                ts.tier,
                ts.title,
                ts.description,
                ts.source,
                ts.arc,
                ts.score_penalty,
                nl.fetched_at        AS label_fetched_at,
                ps.analyzed_at       AS policy_analyzed_at,
                ap.privacy_policy_url
            FROM app_signals as_
            JOIN threat_signals ts  ON ts.signal_key = as_.signal_key
            JOIN app_profiles ap    ON ap.bundle_id = as_.bundle_id
            LEFT JOIN nutrition_labels nl
                ON nl.bundle_id = as_.bundle_id
            LEFT JOIN policy_signals ps
                ON ps.bundle_id = as_.bundle_id
            WHERE as_.bundle_id = :b AND as_.fired = TRUE
            ORDER BY
                CASE ts.tier
                    WHEN 'critical' THEN 1
                    WHEN 'high'     THEN 2
                    WHEN 'medium'   THEN 3
                    ELSE 4
                END,
                ts.score_penalty DESC
            """
        ),
        {"b": bundle_id},
    )
    rows = rows_result.mappings().all()

    source_map = {
        "policy_extraction": "Privacy Policy",
        "sdk_database": "Tracker Database (Exodus Privacy / DuckDuckGo Tracker Radar)",
        "nutrition_label": "Apple App Store Privacy Label",
        "consistency_check": "Consistency Analysis (Label vs. Policy)",
        "att_framework": "Apple ATT Framework Declaration",
    }

    evidence_items = []
    seen_keys: set[str] = set()
    for row in rows:
        if row["signal_key"] in seen_keys:
            continue
        seen_keys.add(row["signal_key"])

        source_type = row["source"]
        if source_type == "nutrition_label":
            source_url = f"https://apps.apple.com/app/{bundle_id}"
            accessed_at = (
                row["label_fetched_at"].isoformat()
                if row["label_fetched_at"]
                else None
            )
        elif source_type in ("policy_extraction", "consistency_check"):
            source_url = row["privacy_policy_url"]
            accessed_at = (
                row["policy_analyzed_at"].isoformat()
                if row["policy_analyzed_at"]
                else None
            )
        else:
            source_url = "https://reports.exodus-privacy.eu.org/api/trackers"
            accessed_at = row["detected_at"].isoformat()

        evidence_items.append(
            {
                "signalKey": row["signal_key"],
                "tier": row["tier"],
                "title": row["title"],
                "description": row["description"],
                "arc": row["arc"],
                "penalty": row["score_penalty"],
                "evidenceText": row["evidence"],
                "sourceType": source_type,
                "sourceLabel": source_map.get(source_type, source_type),
                "sourceUrl": source_url,
                "accessedAt": accessed_at,
                "detectedAt": row["detected_at"].isoformat(),
                "disclaimer": (
                    "This is PrivacyLens's interpretation of publicly available "
                    "information. It is an independent assessment, not a legal finding."
                ),
            }
        )

    return {"bundleId": bundle_id, "evidenceTrail": evidence_items}


def _diff_plain_english(
    old_grade: str,
    new_grade: str,
    direction: str,
    override_reason: str | None,
    arc_changes: list,
) -> str:
    if direction == "unchanged":
        return "This grade did not change when we updated our scoring model."
    if direction == "improved":
        return (
            f"This app's grade improved from {old_grade} to {new_grade} "
            f"under our updated scoring model, which more accurately rewards "
            f"specific and honest privacy disclosures."
        )
    if override_reason:
        short = override_reason.split(".")[0]
        return f"This grade worsened from {old_grade} to {new_grade}. {short}."
    if arc_changes:
        biggest = max(arc_changes, key=lambda x: abs(x["delta"]))
        direction_word = "fell" if biggest["delta"] < 0 else "rose"
        return (
            f"This grade moved from {old_grade} to {new_grade}. "
            f"The biggest change: {biggest['label']} score "
            f"{direction_word} by {abs(biggest['delta'])} points "
            f"under the updated scoring model."
        )
    return f"Grade changed from {old_grade} to {new_grade} under Model v2.0."


# Phase 23C — grade change diff route
@router.get("/{bundle_id}/grade-diff")
async def get_grade_diff(bundle_id: str, db: AsyncSession = Depends(get_db)):
    """
    Returns old vs new grade comparison for display in the
    Grade Change Diff View. Requires risk_scores_archive populated.
    """
    current_result = await db.execute(
        text(
            """
            SELECT overall_grade, overall_score, consistency_score,
                   collection_score, sharing_score, model_version,
                   computed_grade, override_reason, computed_at
            FROM risk_scores WHERE bundle_id = :b
            ORDER BY computed_at DESC LIMIT 1
            """
        ),
        {"b": bundle_id},
    )
    current = current_result.mappings().first()

    archived_result = await db.execute(
        text(
            """
            SELECT overall_grade, overall_score, collection_score,
                   sharing_score, consistency_score, model_version,
                   original_computed_at
            FROM risk_scores_archive
            WHERE bundle_id = :b AND model_version = 'v1.0'
            ORDER BY archived_at DESC LIMIT 1
            """
        ),
        {"b": bundle_id},
    )
    archived = archived_result.mappings().first()

    if not current:
        raise HTTPException(status_code=404, detail="No current score")
    if not archived:
        return {"hasDiff": False, "reason": "No archived score available"}

    grade_order = ["A", "B", "C", "D", "F"]
    old_grade = archived["overall_grade"]
    new_grade = current["overall_grade"]

    old_idx = grade_order.index(old_grade) if old_grade in grade_order else 0
    new_idx = grade_order.index(new_grade) if new_grade in grade_order else 0

    direction = (
        "worsened"
        if new_idx > old_idx
        else "improved"
        if new_idx < old_idx
        else "unchanged"
    )

    arc_changes = []
    for arc, label in [
        ("collection_score", "Data collection"),
        ("sharing_score", "Third-party sharing"),
        ("consistency_score", "Policy clarity"),
    ]:
        old_val = round((archived.get(arc) or 0) * 100)
        new_val = round((current.get(arc) or 0) * 100)
        if abs(old_val - new_val) >= 2:
            arc_changes.append(
                {
                    "arc": arc,
                    "label": label,
                    "oldScore": old_val,
                    "newScore": new_val,
                    "delta": new_val - old_val,
                }
            )

    override_applied = current["computed_grade"] != current["overall_grade"]

    return {
        "hasDiff": direction != "unchanged",
        "direction": direction,
        "oldGrade": old_grade,
        "newGrade": new_grade,
        "oldModel": archived["model_version"],
        "newModel": current["model_version"],
        "overrideApplied": override_applied,
        "overrideReason": current.get("override_reason"),
        "arcChanges": arc_changes,
        "plainEnglish": _diff_plain_english(
            old_grade,
            new_grade,
            direction,
            current.get("override_reason"),
            arc_changes,
        ),
    }
