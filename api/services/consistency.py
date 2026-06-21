from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from api.models.app_profile import TrackerEntry
from api.services.tracker_db import load_trackers_indexed


def _normalize(value: str) -> str:
    return value.lower().strip().replace("_", "").replace("-", "").replace(".", "")


def _score_match(query: str, candidate: str) -> float:
    q = _normalize(query)
    c = _normalize(candidate)
    if not q or not c:
        return 0.0
    if q == c:
        return 1.0
    if q in c or c in q:
        return 0.85
    q_parts = [p for p in query.lower().replace(".", " ").split() if len(p) > 2]
    if q_parts and all(any(p in c for p in [part[:4]]) for part in q_parts[:2]):
        return 0.6
    return 0.0


def _best_tracker_match(
    needle: str,
    trackers: list[TrackerEntry],
    *,
    min_score: float = 0.6,
) -> TrackerEntry | None:
    best: TrackerEntry | None = None
    best_score = 0.0

    for tracker in trackers:
        candidates = [tracker.name, tracker.code_signature or "", *(tracker.aliases or [])]
        for candidate in candidates:
            score = _score_match(needle, candidate)
            if score > best_score:
                best_score = score
                best = tracker

        for domain in tracker.domains or []:
            score = _score_match(needle, domain)
            if score > best_score:
                best_score = score
                best = tracker

    if best_score >= min_score:
        return best
    return None


async def cross_reference_sdks(
    declared_sdks: list[str],
    db: AsyncSession,
    tracking_domains: list[str] | None = None,
) -> list[dict]:
    """
    Match declared SDK names and tracking domains against the tracker database.
    """
    if not declared_sdks and not tracking_domains:
        return []

    index = await load_trackers_indexed(db)
    if not index.trackers:
        return []

    matches: list[dict] = []
    seen: set[str] = set()

    for sdk_name in declared_sdks:
        tracker = _best_tracker_match(sdk_name, index.trackers)
        if tracker is None:
            normalized = _normalize(sdk_name)
            tracker = index.by_name.get(normalized)
            if tracker is None and len(sdk_name) >= 3:
                result = await db.execute(
                    select(TrackerEntry).where(TrackerEntry.name.ilike(f"%{sdk_name}%"))
                )
                tracker = result.scalars().first()

        if tracker is None:
            continue

        key = f"{sdk_name}:{tracker.name}"
        if key in seen:
            continue
        seen.add(key)

        matches.append(
            {
                "sdk_name": sdk_name,
                "tracker_category": tracker.category,
                "risk_level": tracker.risk_level,
                "data_shared_with": tracker.name,
            }
        )

    for domain in tracking_domains or []:
        domain_lower = domain.lower()
        tracker = index.by_domain.get(domain_lower)
        if tracker is None:
            result = await db.execute(
                select(TrackerEntry).where(
                    or_(
                        TrackerEntry.domains.any(domain_lower),
                        TrackerEntry.name.ilike(f"%{domain_lower.split('.')[0]}%"),
                    )
                )
            )
            tracker = result.scalars().first()
        if tracker is None:
            tracker = _best_tracker_match(domain, index.trackers, min_score=0.85)

        if tracker is None:
            continue

        key = f"domain:{domain}:{tracker.name}"
        if key in seen:
            continue
        seen.add(key)

        matches.append(
            {
                "sdk_name": domain,
                "tracker_category": tracker.category,
                "risk_level": tracker.risk_level,
                "data_shared_with": tracker.name,
            }
        )

    return matches


async def check_discrepancies(
    nutrition_label: dict,
    policy_signals: dict,
    sdk_matches: list[dict] | None = None,
) -> list[dict]:
    """
    Compare nutrition label, policy, and detected trackers.
    Surface mismatches as discrepancies.
    """
    discrepancies = []
    sdk_matches = sdk_matches or []
    declared_sdks = nutrition_label.get("declared_sdks") or []

    if not nutrition_label.get("is_tracking"):
        ad_partners = [
            p
            for p in (policy_signals.get("named_third_parties") or [])
            if any(ad in p.lower() for ad in ["meta", "google ads", "facebook", "doubleclick"])
        ]
        if ad_partners:
            discrepancies.append(
                {
                    "flag_type": "tracking_mismatch",
                    "description": (
                        f"Nutrition label claims no tracking but policy names: "
                        f"{', '.join(ad_partners)}"
                    ),
                    "severity": "critical",
                }
            )

    if policy_signals.get("sells_data"):
        discrepancies.append(
            {
                "flag_type": "data_sale_hidden",
                "description": (
                    "Privacy policy discloses data sale not surfaced in App Store label."
                ),
                "severity": "critical",
            }
        )

    label_data = nutrition_label.get("data_types", {})
    policy_categories = policy_signals.get("data_categories_mentioned") or []
    sensitive_in_policy = {"health", "location", "financial", "biometric"}
    for cat in policy_categories:
        cat_key = cat.lower().replace(" ", "_")
        if any(s in cat_key for s in sensitive_in_policy) and cat_key not in label_data:
            discrepancies.append(
                {
                    "flag_type": "undisclosed_data_type",
                    "description": f"Policy mentions '{cat}' but App Store label does not disclose it.",
                    "severity": "warning",
                }
            )

    high_risk_matches = [m for m in sdk_matches if m.get("risk_level") == "high"]
    if high_risk_matches:
        declared_normalized = {_normalize(s) for s in declared_sdks}
        for match in high_risk_matches:
            sdk_name = match.get("sdk_name", "")
            matched_name = match.get("data_shared_with", "")
            sdk_norm = _normalize(sdk_name)
            if sdk_norm and not any(
                sdk_norm in declared or declared in sdk_norm for declared in declared_normalized
            ):
                discrepancies.append(
                    {
                        "flag_type": "undisclosed_sdk",
                        "description": (
                            f"Known high-risk tracker '{matched_name}' detected but not "
                            f"declared on App Store nutrition label."
                        ),
                        "severity": "critical",
                    }
                )

    tracking_domains = nutrition_label.get("tracking_domains") or []
    if tracking_domains and not nutrition_label.get("is_tracking"):
        discrepancies.append(
            {
                "flag_type": "tracking_mismatch",
                "description": (
                    f"App declares tracking domains ({', '.join(tracking_domains[:3])}) "
                    "but nutrition label claims no tracking."
                ),
                "severity": "warning",
            }
        )

    return discrepancies
