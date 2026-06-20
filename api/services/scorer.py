from dataclasses import dataclass


@dataclass
class RiskScore:
    overall_grade: str
    overall_score: float
    collection_score: float
    sharing_score: float
    consistency_score: float
    high_risk_sdks: int
    sells_data: bool


def compute_score(
    nutrition_label: dict,
    policy_signals: dict,
    sdk_matches: list[dict],
    discrepancies: list[dict],
) -> RiskScore:
    """
    Weighted scoring model.
    Lower raw_risk = better. Convert to 0–1 where 1 = safest.
    """
    raw_risk = 0.0

    # Arc 1: Data collection breadth (max 40 points)
    sensitive_types = {
        "precise_location": 10,
        "health": 10,
        "financial": 10,
        "contacts": 8,
        "email": 5,
        "usage_data": 5,
        "identifiers": 8,
        "browsing_history": 10,
        "search_history": 8,
    }
    label_data = nutrition_label.get("data_types", {})
    collection_raw = sum(v for k, v in sensitive_types.items() if k in label_data)
    if nutrition_label.get("is_tracking"):
        collection_raw += 15
    collection_raw = min(collection_raw, 40)
    collection_score = 1 - (collection_raw / 40)
    raw_risk += collection_raw

    # Arc 2: Third-party sharing (max 40 points)
    sharing_raw = 0.0
    if policy_signals.get("sells_data"):
        sharing_raw += 20
    high_risk = [s for s in sdk_matches if s.get("risk_level") == "high"]
    sharing_raw += min(len(high_risk) * 5, 15)
    if policy_signals.get("transfers_internationally"):
        sharing_raw += 5
    sharing_raw = min(sharing_raw, 40)
    sharing_score = 1 - (sharing_raw / 40)
    raw_risk += sharing_raw

    # Arc 3: Consistency / transparency (max 20 points)
    consistency_raw = 0.0
    critical_flags = [d for d in discrepancies if d.get("severity") == "critical"]
    consistency_raw += min(len(critical_flags) * 8, 16)
    if not policy_signals.get("has_opt_out"):
        consistency_raw += 4
    consistency_raw = min(consistency_raw, 20)
    consistency_score = 1 - (consistency_raw / 20)
    raw_risk += consistency_raw

    overall_score = 1 - (raw_risk / 100)

    grade = (
        "A"
        if overall_score >= 0.80
        else "B"
        if overall_score >= 0.65
        else "C"
        if overall_score >= 0.50
        else "D"
        if overall_score >= 0.35
        else "F"
    )

    return RiskScore(
        overall_grade=grade,
        overall_score=round(overall_score, 3),
        collection_score=round(collection_score, 3),
        sharing_score=round(sharing_score, 3),
        consistency_score=round(consistency_score, 3),
        high_risk_sdks=len(high_risk),
        sells_data=policy_signals.get("sells_data", False),
    )
