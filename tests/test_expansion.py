"""Tests for Phases 13–18 expansion endpoints."""

from api.services.family_scanner import detect_family_signals
from api.services.recommendations import generate_recommendations
from api.services.rights_requests import generate_rights_template


def test_generate_recommendations_sells_data():
    recs = generate_recommendations(
        fired_signals=["data_sold"],
        data_types={"contacts": "linked"},
        category="Social Networking",
        sells_data=True,
    )
    assert recs
    assert recs[0].action_type == "delete_account"


def test_gdpr_access_template():
    template = generate_rights_template(
        request_type="gdpr_access",
        user_name="Jane Doe",
        user_email="jane@example.com",
        app_name="Example App",
        developer_name="Example Inc",
        privacy_policy_url="https://example.com/privacy",
    )
    assert template.request_type == "gdpr_access"
    assert "Jane Doe" in template.body
    assert "Example App" in template.subject
    assert "Article 15" in template.body


def test_detect_family_signals_coppa():
    policy = "This app is for children under 13 and collects personal information."
    results = detect_family_signals(
        policy_text=policy,
        nutrition_label={"is_tracking": True},
        sdk_names=["Google AdMob"],
    )
    fired = [r for r in results if r.fired]
    assert any(r.signal_key == "coppa_risk" for r in fired)
