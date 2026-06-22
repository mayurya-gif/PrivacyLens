from dataclasses import dataclass, field

from api.models.schemas import (
    KpiScoreBreakdownSchema,
    ScoreBreakdownLineSchema,
    ScoreBreakdownSchema,
)
from api.services.signal_detector import SignalResult

ARC_MAX = {"collection": 40.0, "sharing": 40.0, "consistency": 20.0}

GRADE_ORDER = {"A": 0, "B": 1, "C": 2, "D": 3, "F": 4}


@dataclass
class RiskScore:
    overall_grade: str
    overall_score: float
    collection_score: float
    sharing_score: float
    consistency_score: float
    high_risk_sdks: int
    sells_data: bool
    critical_count: int = 0
    high_count: int = 0
    medium_count: int = 0
    info_count: int = 0
    fired_signals: list[str] = field(default_factory=list)
    verdict: str = ""


def _arc_penalties(
    signals: list[SignalResult],
    signal_catalogue: dict[str, dict],
) -> tuple[dict[str, float], dict[str, list[ScoreBreakdownLineSchema]], dict[str, int]]:
    arc_penalty = {"collection": 0.0, "sharing": 0.0, "consistency": 0.0}
    arc_lines: dict[str, list[ScoreBreakdownLineSchema]] = {
        "collection": [],
        "sharing": [],
        "consistency": [],
    }
    tier_counts = {"critical": 0, "high": 0, "medium": 0, "info": 0}

    for sig in signals:
        if not sig.fired:
            continue
        meta = signal_catalogue.get(sig.signal_key)
        if not meta:
            continue
        arc = meta["arc"]
        penalty = float(meta["score_penalty"])
        tier = meta["tier"]
        tier_counts[tier] += 1
        if penalty > 0:
            arc_penalty[arc] = min(arc_penalty[arc] + penalty, ARC_MAX[arc])
            arc_lines[arc].append(
                ScoreBreakdownLineSchema(
                    label=meta.get("title", sig.signal_key),
                    points=penalty,
                )
            )

    for arc, max_pts in ARC_MAX.items():
        if not arc_lines[arc]:
            arc_lines[arc].append(
                ScoreBreakdownLineSchema(
                    label="No signal penalties applied",
                    points=0.0,
                )
            )

    return arc_penalty, arc_lines, tier_counts


def generate_verdict(
    grade: str,
    sells_data: bool,
    tier_counts: dict[str, int],
    fired_keys: list[str],
) -> str:
    if sells_data or "data_sold" in fired_keys:
        return (
            "This app sells your personal data to third-party companies — "
            "your information is treated as a product."
        )
    if "fingerprinting_sdk" in fired_keys:
        return (
            "This app uses fingerprinting to track you without your consent, "
            "bypassing Apple's privacy controls."
        )
    if "label_policy_mismatch" in fired_keys:
        return (
            "This app's App Store privacy label is inconsistent with its "
            "actual policy — it collects more than it publicly declares."
        )
    if grade == "A":
        return (
            "This app respects your privacy — minimal data collected, "
            "no known trackers, and transparent practices."
        )
    if grade == "B":
        return (
            "Good privacy practices with minor concerns. "
            "Generally safe to use with standard caution."
        )
    if grade == "C":
        return (
            "Mixed privacy signals. Review what this app collects "
            "before continuing to use it."
        )
    if grade == "D":
        return (
            "Significant privacy concerns: this app collects substantial data "
            "and shares it widely with third parties."
        )
    return (
        "Serious privacy risks detected. This app has multiple red flags "
        "across data collection, sharing, and transparency."
    )


def compute_score_from_signals(
    signals: list[SignalResult],
    signal_catalogue: dict[str, dict],
    sdk_matches: list[dict],
) -> RiskScore:
    arc_penalty, _, tier_counts = _arc_penalties(signals, signal_catalogue)

    collection_score = 1.0 - (arc_penalty["collection"] / ARC_MAX["collection"])
    sharing_score = 1.0 - (arc_penalty["sharing"] / ARC_MAX["sharing"])
    consistency_score = 1.0 - (arc_penalty["consistency"] / ARC_MAX["consistency"])

    overall = collection_score * 0.40 + sharing_score * 0.40 + consistency_score * 0.20

    grade = (
        "A"
        if overall >= 0.80
        else "B"
        if overall >= 0.65
        else "C"
        if overall >= 0.50
        else "D"
        if overall >= 0.35
        else "F"
    )

    fired_keys = [
        sig.signal_key
        for sig in signals
        if sig.fired
        and signal_catalogue.get(sig.signal_key, {}).get("tier") != "info"
    ]
    sells_data = any(sig.signal_key == "data_sold" and sig.fired for sig in signals)
    high_risk_sdks = sum(1 for s in sdk_matches if s.get("risk_level") == "high")

    return RiskScore(
        overall_grade=grade,
        overall_score=round(overall, 4),
        collection_score=round(collection_score, 4),
        sharing_score=round(sharing_score, 4),
        consistency_score=round(consistency_score, 4),
        high_risk_sdks=high_risk_sdks,
        sells_data=sells_data,
        critical_count=tier_counts["critical"],
        high_count=tier_counts["high"],
        medium_count=tier_counts["medium"],
        info_count=tier_counts["info"],
        fired_signals=fired_keys,
        verdict=generate_verdict(grade, sells_data, tier_counts, fired_keys),
    )


def apply_vagueness_to_risk_score(score: RiskScore, v_score: "VaguenessScore") -> RiskScore:
    """Replace the consistency arc with the vagueness-derived clarity score."""
    from api.services.vagueness_scorer import VaguenessScore

    assert isinstance(v_score, VaguenessScore)

    score.consistency_score = round(v_score.overall_score / 100, 4)
    overall = (
        score.collection_score * 0.40
        + score.sharing_score * 0.40
        + score.consistency_score * 0.20
    )
    score.overall_score = round(overall, 4)
    score.overall_grade = (
        "A"
        if overall >= 0.80
        else "B"
        if overall >= 0.65
        else "C"
        if overall >= 0.50
        else "D"
        if overall >= 0.35
        else "F"
    )
    fired_keys = list(score.fired_signals or [])
    tier_counts = {
        "critical": score.critical_count,
        "high": score.high_count,
        "medium": score.medium_count,
        "info": score.info_count,
    }
    score.verdict = generate_verdict(
        score.overall_grade,
        score.sells_data,
        tier_counts,
        fired_keys,
    )
    return score


def build_score_breakdown(
    signals: list[SignalResult],
    signal_catalogue: dict[str, dict],
) -> ScoreBreakdownSchema:
    arc_penalty, arc_lines, _ = _arc_penalties(signals, signal_catalogue)

    def kpi_breakdown(
        arc: str,
        max_risk: float,
        formula: str,
    ) -> KpiScoreBreakdownSchema:
        score = 1.0 - (arc_penalty[arc] / max_risk)
        return KpiScoreBreakdownSchema(
            risk_points=round(arc_penalty[arc], 1),
            max_risk_points=max_risk,
            score=round(score, 3),
            score_percent=round(score * 100),
            formula=formula,
            lines=arc_lines[arc],
        )

    return ScoreBreakdownSchema(
        collection=kpi_breakdown(
            "collection",
            ARC_MAX["collection"],
            "Score = 100% − (signal risk points ÷ 40 × 100%)",
        ),
        sharing=kpi_breakdown(
            "sharing",
            ARC_MAX["sharing"],
            "Score = 100% − (signal risk points ÷ 40 × 100%)",
        ),
        transparency=kpi_breakdown(
            "consistency",
            ARC_MAX["consistency"],
            "Score = 100% − (signal risk points ÷ 20 × 100%)",
        ),
    )


def compute_score(
    nutrition_label: dict,
    policy_signals: dict,
    sdk_matches: list[dict],
    discrepancies: list[dict],
    *,
    signals: list[SignalResult] | None = None,
    signal_catalogue: dict[str, dict] | None = None,
) -> RiskScore:
    """Backward-compatible entry: runs detector if signals not supplied."""
    from api.services.signal_detector import detect_signals

    if signals is None:
        signals = detect_signals(
            nutrition_label,
            policy_signals,
            sdk_matches,
            declared_sdks=nutrition_label.get("declared_sdks"),
        )
    if signal_catalogue is None:
        from api.data.seed_signals import SIGNALS

        signal_catalogue = {
            s["signal_key"]: {
                "tier": s["tier"],
                "arc": s["arc"],
                "score_penalty": s["score_penalty"],
                "title": s["title"],
            }
            for s in SIGNALS
        }
    return compute_score_from_signals(signals, signal_catalogue, sdk_matches)
