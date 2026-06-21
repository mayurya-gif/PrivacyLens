"""Aggregate privacy health score across scanned apps."""

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from api.models.app_profile import RiskScore


@dataclass
class HealthScore:
    score: int
    grade: str
    apps_scanned: int
    critical_apps: int
    top_risk: str
    improvement_tip: str
    collection_avg: float
    sharing_avg: float
    consistency_avg: float


async def compute_health_score(bundle_ids: list[str], db: AsyncSession) -> HealthScore | None:
    if not bundle_ids:
        return None

    rows: list[RiskScore] = []
    for bundle_id in bundle_ids:
        result = await db.execute(
            select(RiskScore)
            .where(RiskScore.bundle_id == bundle_id)
            .order_by(RiskScore.computed_at.desc())
            .limit(1)
        )
        score = result.scalar_one_or_none()
        if score:
            rows.append(score)

    if not rows:
        return None

    scores = [r.overall_score for r in rows]
    avg_score = sum(scores) / len(scores)
    collection_avg = sum(r.collection_score for r in rows) / len(rows)
    sharing_avg = sum(r.sharing_score for r in rows) / len(rows)
    consistency_avg = sum(r.consistency_score for r in rows) / len(rows)

    critical_apps = sum(1 for r in rows if r.overall_grade in ("D", "F"))
    sells_data_count = sum(1 for r in rows if r.sells_data)

    weakest = min(
        [
            ("data collection", collection_avg),
            ("third-party sharing", sharing_avg),
            ("policy transparency", consistency_avg),
        ],
        key=lambda x: x[1],
    )

    if sells_data_count > 0:
        top_risk = f"{sells_data_count} of your apps sell your personal data to third parties."
    elif critical_apps > 0:
        top_risk = f"{critical_apps} of your apps have critical privacy concerns."
    else:
        top_risk = f"Your biggest exposure is {weakest[0]}."

    if weakest[0] == "data collection":
        tip = (
            "Review location and contacts permissions — go to Settings → Privacy & Security "
            "and revoke access from apps that don't need it."
        )
    elif weakest[0] == "third-party sharing":
        tip = (
            "Opt out of cross-app tracking — go to Settings → Privacy & Security → Tracking "
            "and disable for apps you don't trust."
        )
    else:
        tip = (
            "Check for apps whose privacy labels don't match their actual policy — "
            "see the Consistency flag in each app's detail."
        )

    score_int = round(avg_score * 100)
    grade = (
        "A"
        if score_int >= 80
        else "B"
        if score_int >= 65
        else "C"
        if score_int >= 50
        else "D"
        if score_int >= 35
        else "F"
    )

    return HealthScore(
        score=score_int,
        grade=grade,
        apps_scanned=len(rows),
        critical_apps=critical_apps,
        top_risk=top_risk,
        improvement_tip=tip,
        collection_avg=round(collection_avg, 3),
        sharing_avg=round(sharing_avg, 3),
        consistency_avg=round(consistency_avg, 3),
    )
