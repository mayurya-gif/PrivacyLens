"""Public transparency endpoints — signal catalogue, policy analyser, corrections."""

from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from api.config import settings
from api.database import get_db
from api.middleware.rate_limit import limiter

router = APIRouter(tags=["transparency"])


@router.get("/signals/catalogue")
async def get_signal_catalogue(db: AsyncSession = Depends(get_db)):
    """Public endpoint listing all signals. Used by the Signal Dictionary page."""
    result = await db.execute(
        text(
            """
            SELECT signal_key, tier, title, description, source,
                   score_penalty, arc
            FROM threat_signals
            ORDER BY
                CASE tier
                    WHEN 'critical' THEN 1
                    WHEN 'high'     THEN 2
                    WHEN 'medium'   THEN 3
                    ELSE 4
                END,
                score_penalty DESC
            """
        )
    )
    rows = result.mappings().all()
    return {"signals": [dict(r) for r in rows]}


@router.post("/analyse-policy")
@limiter.limit("10/minute")
async def analyse_policy_text(request: Request, payload: dict):
    """
    Public endpoint for the Live Vagueness Analyser web tool.
    Accepts raw policy text, returns vagueness analysis.
    """
    from api.services.vagueness_scorer import score_policy

    policy_text = payload.get("policy_text", "")
    if len(policy_text) < 50:
        raise HTTPException(
            status_code=422,
            detail="Policy text too short (minimum 50 characters)",
        )
    if len(policy_text) > 100_000:
        raise HTTPException(
            status_code=422,
            detail="Policy text too long (maximum 100,000 characters)",
        )

    v_score = score_policy(policy_text)

    return {
        "overall_score": v_score.overall_score,
        "grade": v_score.grade,
        "grade_letter": v_score.grade_letter,
        "modality_density": v_score.modality_density,
        "condition_density": v_score.condition_density,
        "generalization_density": v_score.generalization_density,
        "quantifier_density": v_score.quantifier_density,
        "reassurance_count": v_score.reassurance_count,
        "specificity_score": v_score.specificity_score,
        "flesch_kincaid_grade": v_score.flesch_kincaid_grade,
        "word_count": v_score.word_count,
        "sentence_count": v_score.sentence_count,
        "flagged_sentences": v_score.flagged_sentences[:5],
    }


@router.post("/corrections/submit")
async def submit_correction(payload: dict, db: AsyncSession = Depends(get_db)):
    """Receives a developer correction request with a 14-business-day SLA."""
    required = ["bundle_id", "developer_email", "dispute_description"]
    for field in required:
        if not payload.get(field):
            raise HTTPException(
                status_code=422,
                detail=f"Missing required field: {field}",
            )

    sla_deadline = datetime.utcnow() + timedelta(days=20)

    app_result = await db.execute(
        text("SELECT app_name FROM app_profiles WHERE bundle_id = :b"),
        {"b": payload["bundle_id"]},
    )
    app_row = app_result.mappings().first()

    result = await db.execute(
        text(
            """
            INSERT INTO correction_requests (
                bundle_id, app_name, developer_email,
                disputed_signal_key, dispute_description,
                evidence_url, status, sla_deadline
            ) VALUES (
                :bundle_id, :app_name, :developer_email,
                :signal_key, :description, :evidence_url,
                'pending', :sla
            )
            RETURNING id
            """
        ),
        {
            "bundle_id": payload["bundle_id"],
            "app_name": app_row["app_name"] if app_row else payload["bundle_id"],
            "developer_email": payload["developer_email"],
            "signal_key": payload.get("disputed_signal_key"),
            "description": payload["dispute_description"],
            "evidence_url": payload.get("evidence_url"),
            "sla": sla_deadline,
        },
    )
    request_id = result.scalar_one()

    return {
        "request_id": request_id,
        "status": "pending",
        "sla_deadline": sla_deadline.isoformat(),
        "message": (
            "Your correction request has been received. "
            "We will review and respond within 14 business days. "
            f"Reference: CR-{request_id:06d}"
        ),
    }


@router.get("/corrections/status/{request_id}")
async def get_correction_status(request_id: int, db: AsyncSession = Depends(get_db)):
    """Let developers check the status of their correction request."""
    result = await db.execute(
        text("SELECT * FROM correction_requests WHERE id = :id"),
        {"id": request_id},
    )
    row = result.mappings().first()
    if not row:
        raise HTTPException(status_code=404, detail="Request not found")
    return {
        "request_id": row["id"],
        "status": row["status"],
        "outcome_description": row["outcome_description"],
        "submitted_at": row["submitted_at"].isoformat(),
        "sla_deadline": row["sla_deadline"].isoformat() if row["sla_deadline"] else None,
        "resolved_at": row["resolved_at"].isoformat() if row["resolved_at"] else None,
    }


@router.get("/transparency/annual-stats")
async def get_annual_transparency_stats(
    year: int = Query(default=2026),
    db: AsyncSession = Depends(get_db),
):
    """Returns aggregated statistics for the annual transparency report."""
    grade_result = await db.execute(
        text(
            """
            SELECT overall_grade, COUNT(*) as n
            FROM risk_scores WHERE model_version = 'v2.0'
            GROUP BY overall_grade ORDER BY overall_grade
            """
        )
    )
    grade_dist = grade_result.mappings().all()

    override_result = await db.execute(
        text(
            """
            SELECT COUNT(*) as n FROM risk_scores
            WHERE model_version = 'v2.0'
              AND override_reason IS NOT NULL
            """
        )
    )
    override_count = override_result.mappings().first()["n"]

    corrections_result = await db.execute(
        text(
            """
            SELECT
                COUNT(*) FILTER (WHERE status = 'pending') AS pending,
                COUNT(*) FILTER (WHERE status = 'under_review') AS under_review,
                COUNT(*) FILTER (WHERE status = 'corrected') AS corrected,
                COUNT(*) FILTER (WHERE status = 'upheld') AS upheld,
                COUNT(*) FILTER (WHERE status = 'partial') AS partial,
                COUNT(*) AS total
            FROM correction_requests
            WHERE EXTRACT(YEAR FROM submitted_at) = :year
            """
        ),
        {"year": year},
    )
    corrections = corrections_result.mappings().first()

    total_result = await db.execute(text("SELECT COUNT(*) as n FROM app_profiles"))
    total_apps = total_result.mappings().first()["n"]

    signal_result = await db.execute(
        text(
            """
            SELECT ts.title, COUNT(as_.id) as fire_count
            FROM app_signals as_
            JOIN threat_signals ts ON ts.signal_key = as_.signal_key
            WHERE as_.fired = TRUE
            GROUP BY ts.title
            ORDER BY fire_count DESC
            LIMIT 10
            """
        )
    )
    signal_rates = signal_result.mappings().all()

    return {
        "year": year,
        "total_apps_analysed": total_apps,
        "grade_distribution": [dict(r) for r in grade_dist],
        "override_count": override_count,
        "correction_requests": dict(corrections),
        "top_signals": [dict(r) for r in signal_rates],
        "generated_at": datetime.utcnow().isoformat(),
    }
