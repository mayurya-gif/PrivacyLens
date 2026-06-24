"""Identify analytics SDKs that are informational — not scored as threats."""

from api.services.signal_detector import ANALYTICS_SDK_KEYWORDS


def _is_analytics_sdk(match: dict) -> bool:
    if match.get("risk_level") == "high":
        return False
    category = (match.get("tracker_category") or "").lower()
    if category in ("advertising", "fingerprinting"):
        return False
    if category == "analytics":
        return True
    blob = f"{match.get('sdk_name', '')} {match.get('data_shared_with', '')}".lower()
    return any(keyword in blob for keyword in ANALYTICS_SDK_KEYWORDS)


def _is_analytics_declared(name: str) -> bool:
    lowered = name.lower()
    return any(keyword in lowered for keyword in ANALYTICS_SDK_KEYWORDS)


def list_analytics_sdks(
    sdk_matches: list[dict],
    declared_sdks: list[str] | None = None,
) -> list[dict]:
    """Return non-threat analytics SDKs for KPI transparency."""
    results: list[dict] = []
    seen: set[str] = set()

    for match in sdk_matches or []:
        if not _is_analytics_sdk(match):
            continue
        name = match.get("sdk_name") or match.get("data_shared_with")
        if not name:
            continue
        key = name.lower()
        if key in seen:
            continue
        seen.add(key)
        results.append(
            {
                "sdk_name": name,
                "tracker_category": match.get("tracker_category") or "analytics",
                "risk_level": match.get("risk_level") or "low",
                "data_shared_with": match.get("data_shared_with"),
            }
        )

    for declared in declared_sdks or []:
        if not _is_analytics_declared(declared):
            continue
        key = declared.lower()
        if key in seen:
            continue
        seen.add(key)
        results.append(
            {
                "sdk_name": declared,
                "tracker_category": "analytics",
                "risk_level": "low",
                "data_shared_with": None,
            }
        )

    return results
