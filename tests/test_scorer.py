import pytest

from api.services.consistency import check_discrepancies
from api.services.scorer import compute_score


def test_compute_score_minimal_data():
    score = compute_score(
        nutrition_label={"data_types": {}, "is_tracking": False},
        policy_signals={
            "sells_data": False,
            "has_opt_out": True,
            "transfers_internationally": False,
        },
        sdk_matches=[],
        discrepancies=[],
    )
    assert score.overall_grade == "A"
    assert score.overall_score >= 0.80
    assert score.sells_data is False


def test_compute_score_sells_data():
    score = compute_score(
        nutrition_label={"data_types": {"email": "linked"}, "is_tracking": True},
        policy_signals={
            "sells_data": True,
            "has_opt_out": False,
            "transfers_internationally": True,
        },
        sdk_matches=[{"risk_level": "high"}, {"risk_level": "high"}],
        discrepancies=[{"severity": "critical"}],
    )
    assert score.overall_grade in ("D", "F")
    assert score.sells_data is True
    assert score.high_risk_sdks == 2


@pytest.mark.asyncio
async def test_check_discrepancies_tracking_mismatch():
    discs = await check_discrepancies(
        nutrition_label={"is_tracking": False, "data_types": {}},
        policy_signals={"named_third_parties": ["Meta Ads", "Google Analytics"], "sells_data": False},
    )
    assert any(d["flag_type"] == "tracking_mismatch" for d in discs)


@pytest.mark.asyncio
async def test_check_discrepancies_data_sale():
    discs = await check_discrepancies(
        nutrition_label={"is_tracking": False, "data_types": {}},
        policy_signals={"sells_data": True},
    )
    assert any(d["flag_type"] == "data_sale_hidden" for d in discs)
