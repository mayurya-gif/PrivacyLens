"""Retention and habit-loop endpoints — exposure, progress, radar, watchlist."""

from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from api.database import get_db

router = APIRouter(tags=["retention"])


def _exposure_plain_english(companies: int, apps: int, selling: int) -> str:
    if selling > 0:
        return (
            f"Across your {apps} scanned apps, your data reaches an estimated "
            f"{companies} companies — including {selling} that may sell it."
        )
    return (
        f"Across your {apps} scanned apps, your data is shared with an "
        f"estimated {companies} companies."
    )


# Phase 24B — data exposure quantifier
@router.post("/exposure/quantify")
async def quantify_exposure(bundle_ids: list[str], db: AsyncSession = Depends(get_db)):
    """Aggregates estimated data sharing exposure across scanned apps."""
    if not bundle_ids:
        return {
            "totalCompanies": 0,
            "appsScanned": 0,
            "appsSellingData": 0,
            "topCompanies": [],
            "dataTypeExposure": {},
            "plainEnglish": "Scan apps to see your data footprint.",
        }

    third_parties_result = await db.execute(
        text(
            """
            SELECT DISTINCT unnest(named_third_parties) AS company
            FROM policy_signals
            WHERE bundle_id = ANY(CAST(:ids AS text[]))
              AND named_third_parties IS NOT NULL
            """
        ),
        {"ids": bundle_ids},
    )
    third_parties = {r["company"] for r in third_parties_result.mappings().all() if r["company"]}

    sdk_result = await db.execute(
        text(
            """
            SELECT DISTINCT data_shared_with
            FROM sdk_matches
            WHERE bundle_id = ANY(CAST(:ids AS text[]))
              AND data_shared_with IS NOT NULL
              AND risk_level IN ('high', 'medium')
            """
        ),
        {"ids": bundle_ids},
    )
    sdk_companies = {
        r["data_shared_with"] for r in sdk_result.mappings().all() if r["data_shared_with"]
    }

    all_companies = third_parties | sdk_companies

    label_result = await db.execute(
        text(
            """
            SELECT DISTINCT ON (bundle_id) data_types
            FROM nutrition_labels
            WHERE bundle_id = ANY(CAST(:ids AS text[]))
            ORDER BY bundle_id, fetched_at DESC
            """
        ),
        {"ids": bundle_ids},
    )
    category_counts: dict[str, int] = {}
    for row in label_result.mappings().all():
        data_types = row["data_types"] or {}
        if isinstance(data_types, dict):
            for dtype in data_types.keys():
                category_counts[dtype] = category_counts.get(dtype, 0) + 1

    selling_result = await db.execute(
        text(
            """
            SELECT COUNT(DISTINCT bundle_id) AS n FROM app_signals
            WHERE bundle_id = ANY(CAST(:ids AS text[]))
              AND signal_key = 'data_sold'
              AND fired = TRUE
            """
        ),
        {"ids": bundle_ids},
    )
    selling_count = selling_result.mappings().first()["n"] or 0

    return {
        "totalCompanies": len(all_companies),
        "appsScanned": len(bundle_ids),
        "appsSellingData": selling_count,
        "topCompanies": sorted(all_companies)[:10],
        "dataTypeExposure": category_counts,
        "plainEnglish": _exposure_plain_english(
            len(all_companies), len(bundle_ids), selling_count
        ),
    }


def _score_to_grade(score: int) -> str:
    if score >= 500:
        return "A"
    if score >= 300:
        return "B"
    if score >= 150:
        return "C"
    if score >= 50:
        return "D"
    return "F"


def _next_milestone(score: int) -> int:
    for milestone in [50, 150, 300, 500, 1000]:
        if score < milestone:
            return milestone
    return score + 500


def _progress_plain_english(score: int, actions: int, streak: int) -> str:
    if score == 0:
        return "Take your first action to start improving your privacy."
    streak_text = f" {streak}-week streak!" if streak > 1 else ""
    return (
        f"{actions} action{'s' if actions != 1 else ''} completed. "
        f"Score: {score} points.{streak_text}"
    )


# Phase 24C — privacy score progress routes
@router.post("/progress/record-action")
async def record_privacy_action(payload: dict, db: AsyncSession = Depends(get_db)):
    """Record a privacy-protective action and award points."""
    points_map = {
        "permission_revoked": 15,
        "app_switched": 25,
        "deletion_requested": 20,
        "breach_secured": 30,
        "app_removed": 20,
    }

    device_token = payload.get("device_token", "")
    action_type = payload.get("action_type", "")
    points = points_map.get(action_type, 10)
    current_week = datetime.utcnow().strftime("%Y-W%W")

    await db.execute(
        text(
            """
            INSERT INTO privacy_actions
              (device_token, action_type, bundle_id, description, points_earned)
            VALUES (:t, :at, :b, :desc, :pts)
            """
        ),
        {
            "t": device_token,
            "at": action_type,
            "b": payload.get("bundle_id"),
            "desc": payload.get("description"),
            "pts": points,
        },
    )

    existing_result = await db.execute(
        text("SELECT * FROM privacy_progress WHERE device_token = :t"),
        {"t": device_token},
    )
    existing = existing_result.mappings().first()

    if existing is None:
        await db.execute(
            text(
                """
                INSERT INTO privacy_progress
                  (device_token, total_score, actions_completed,
                   current_streak_weeks, last_action_week)
                VALUES (:t, :pts, 1, 1, :week)
                """
            ),
            {"t": device_token, "pts": points, "week": current_week},
        )
    else:
        last_week = existing["last_action_week"]
        streak = existing["current_streak_weeks"]
        if last_week != current_week:
            prev_week_num = datetime.utcnow().isocalendar()[1] - 1
            expected_prev = f"{datetime.utcnow().year}-W{prev_week_num:02d}"
            streak = streak + 1 if last_week == expected_prev else 1

        await db.execute(
            text(
                """
                UPDATE privacy_progress SET
                  total_score = total_score + :pts,
                  actions_completed = actions_completed + 1,
                  current_streak_weeks = :streak,
                  last_action_week = :week,
                  updated_at = NOW()
                WHERE device_token = :t
                """
            ),
            {"pts": points, "streak": streak, "week": current_week, "t": device_token},
        )

    return {"pointsEarned": points, "actionType": action_type}


@router.get("/progress/summary")
async def get_progress_summary(
    device_token: str = Query(...),
    db: AsyncSession = Depends(get_db),
):
    """Return privacy score progress for a device."""
    result = await db.execute(
        text("SELECT * FROM privacy_progress WHERE device_token = :t"),
        {"t": device_token},
    )
    row = result.mappings().first()
    if not row:
        return {
            "totalScore": 0,
            "actionsCompleted": 0,
            "currentStreakWeeks": 0,
            "grade": _score_to_grade(0),
            "nextMilestone": 100,
            "plainEnglish": "Take your first action to start improving your privacy.",
        }

    score = row["total_score"]
    return {
        "totalScore": score,
        "actionsCompleted": row["actions_completed"],
        "currentStreakWeeks": row["current_streak_weeks"],
        "grade": _score_to_grade(score),
        "nextMilestone": _next_milestone(score),
        "plainEnglish": _progress_plain_english(
            score, row["actions_completed"], row["current_streak_weeks"]
        ),
    }


# Phase 24D — watchlist bundle IDs
@router.get("/watchlist/ids")
async def get_watchlist_bundle_ids(
    device_token: str = Query(...),
    db: AsyncSession = Depends(get_db),
):
    rows_result = await db.execute(
        text("SELECT bundle_id FROM user_watchlist WHERE device_token = :t"),
        {"t": device_token},
    )
    rows = rows_result.mappings().all()
    return {"bundleIds": [r["bundle_id"] for r in rows]}


# Phase 24F — new app radar
@router.get("/radar/trending")
async def get_trending_new_apps(limit: int = 5, db: AsyncSession = Depends(get_db)):
    """Recently graded apps for new-app alerts."""
    recent_cutoff = datetime.utcnow() - timedelta(days=14)

    rows_result = await db.execute(
        text(
            """
            SELECT ap.bundle_id, ap.app_name, ap.category,
                   ap.icon_url, ap.app_store_url,
                   rs.overall_grade, rs.overall_score,
                   rs.sells_data, rs.override_reason,
                   ap.created_at
            FROM app_profiles ap
            JOIN risk_scores rs ON rs.bundle_id = ap.bundle_id
            WHERE ap.created_at > :cutoff
              AND rs.model_version = 'v2.0'
            ORDER BY ap.created_at DESC
            LIMIT :limit
            """
        ),
        {"cutoff": recent_cutoff, "limit": limit},
    )
    rows = rows_result.mappings().all()

    return {
        "apps": [
            {
                "bundleId": r["bundle_id"],
                "appName": r["app_name"],
                "category": r["category"],
                "iconUrl": r["icon_url"],
                "grade": r["overall_grade"],
                "sellsData": r["sells_data"],
                "overrideReason": r["override_reason"],
                "gradedAt": r["created_at"].isoformat(),
            }
            for r in rows
        ]
    }
