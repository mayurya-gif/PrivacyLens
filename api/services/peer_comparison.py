from sqlalchemy import delete, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from api.models.app_profile import AppProfile, RiskScore
from api.models.threat_intel import CategoryRanking


async def compute_category_rankings(db: AsyncSession) -> None:
    """Rank all apps within each App Store category by latest overall_score."""
    await db.execute(delete(CategoryRanking))

    await db.execute(
        text(
            """
            INSERT INTO category_rankings
              (bundle_id, category, rank_in_category, total_in_category, percentile)
            SELECT
                ap.bundle_id,
                ap.category,
                RANK() OVER (
                    PARTITION BY ap.category ORDER BY rs.overall_score DESC
                )::int AS rank_in_category,
                COUNT(*) OVER (PARTITION BY ap.category)::int AS total_in_category,
                PERCENT_RANK() OVER (
                    PARTITION BY ap.category ORDER BY rs.overall_score
                )::float AS percentile
            FROM app_profiles ap
            JOIN LATERAL (
                SELECT overall_score
                FROM risk_scores
                WHERE bundle_id = ap.bundle_id
                ORDER BY computed_at DESC
                LIMIT 1
            ) rs ON TRUE
            WHERE ap.category IS NOT NULL
            """
        )
    )


async def get_peer_summary(bundle_id: str, db: AsyncSession) -> dict | None:
    result = await db.execute(
        select(CategoryRanking).where(CategoryRanking.bundle_id == bundle_id)
    )
    row = result.scalar_one_or_none()
    if not row or not row.total_in_category or row.total_in_category < 3:
        return None

    rank = row.rank_in_category or 0
    total = row.total_in_category or 0
    pct = row.percentile or 0.0
    category = row.category or "this category"

    if pct >= 0.80:
        verdict = f"One of the most privacy-respecting {category} apps we've analysed."
    elif pct >= 0.60:
        verdict = f"Better than most {category} apps for privacy ({rank} of {total} analysed)."
    elif pct >= 0.40:
        verdict = f"Average privacy practices among {category} apps ({rank} of {total} analysed)."
    elif pct >= 0.20:
        verdict = f"Worse than most {category} apps for privacy ({rank} of {total} analysed)."
    else:
        verdict = f"Among the worst {category} apps for privacy ({rank} of {total} analysed)."

    return {
        "rank": rank,
        "total": total,
        "percentile": round(pct, 2),
        "category": category,
        "verdict": verdict,
    }
