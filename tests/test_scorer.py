import pytest

from api.data.seed_signals import SIGNALS
from api.services.scorer import build_score_breakdown, compute_score
from api.services.signal_detector import detect_signals


def _catalogue() -> dict[str, dict]:
    return {
        s["signal_key"]: {
            "tier": s["tier"],
            "arc": s["arc"],
            "score_penalty": s["score_penalty"],
            "title": s["title"],
        }
        for s in SIGNALS
    }


def test_compute_score_minimal_data():
    nutrition = {"data_types": {}, "is_tracking": False, "declared_sdks": []}
    policy = {
        "sells_data": False,
        "has_opt_out": True,
        "transfers_internationally": False,
        "raw_policy_text": "",
    }
    signals = detect_signals(nutrition, policy, [], [])
    score = compute_score(nutrition, policy, [], [], signals=signals, signal_catalogue=_catalogue())
    assert score.overall_grade == "A"
    assert score.overall_score >= 0.80
    assert score.sells_data is False
    assert score.verdict


def test_compute_score_sells_data():
    nutrition = {"data_types": {"email": "linked"}, "is_tracking": True, "declared_sdks": []}
    policy = {
        "sells_data": True,
        "has_opt_out": False,
        "transfers_internationally": True,
        "raw_policy_text": "",
    }
    sdk_matches = [{"risk_level": "high"}, {"risk_level": "high"}]
    signals = detect_signals(nutrition, policy, sdk_matches, [])
    score = compute_score(
        nutrition, policy, sdk_matches, [{"severity": "critical"}],
        signals=signals,
        signal_catalogue=_catalogue(),
    )
    assert score.overall_grade in ("D", "F")
    assert score.sells_data is True
    assert score.high_risk_sdks == 2
    assert "sells" in score.verdict.lower()


def test_build_score_breakdown_collection():
    nutrition = {
        "data_types": {"precise_location": "linked"},
        "is_tracking": False,
        "declared_sdks": [],
    }
    policy = {"sells_data": False, "has_opt_out": True, "raw_policy_text": ""}
    signals = detect_signals(nutrition, policy, [], [])
    breakdown = build_score_breakdown(signals, _catalogue())
    assert breakdown.collection.risk_points >= 10
    assert breakdown.collection.score_percent < 100


def test_build_score_breakdown_sharing():
    nutrition = {"data_types": {}, "is_tracking": False, "declared_sdks": []}
    policy = {
        "sells_data": True,
        "has_opt_out": False,
        "transfers_internationally": True,
        "raw_policy_text": "",
    }
    sdk_matches = [{"risk_level": "high"}, {"risk_level": "high"}]
    signals = detect_signals(nutrition, policy, sdk_matches, [])
    breakdown = build_score_breakdown(signals, _catalogue())
    assert breakdown.sharing.risk_points >= 20
    assert any("sold" in line.label.lower() or "Data sold" in line.label for line in breakdown.sharing.lines)


def test_build_score_breakdown_transparency():
    nutrition = {"data_types": {}, "is_tracking": False, "declared_sdks": []}
    policy = {"has_opt_out": False, "raw_policy_text": "we may update at any time without notice"}
    signals = detect_signals(nutrition, policy, [], [])
    breakdown = build_score_breakdown(signals, _catalogue())
    assert breakdown.transparency.risk_points >= 16


@pytest.mark.asyncio
async def test_check_discrepancies_tracking_mismatch():
    from api.services.consistency import check_discrepancies

    discs = await check_discrepancies(
        nutrition_label={"is_tracking": False, "data_types": {}},
        policy_signals={"named_third_parties": ["Meta Ads", "Google Analytics"], "sells_data": False},
    )
    assert any(d["flag_type"] == "tracking_mismatch" for d in discs)


@pytest.mark.asyncio
async def test_check_discrepancies_data_sale():
    from api.services.consistency import check_discrepancies

    discs = await check_discrepancies(
        nutrition_label={"is_tracking": False, "data_types": {}},
        policy_signals={"sells_data": True},
    )
    assert any(d["flag_type"] == "data_sale_hidden" for d in discs)
