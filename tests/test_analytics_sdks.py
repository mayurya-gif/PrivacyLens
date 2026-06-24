from api.services.analytics_sdks import list_analytics_sdks


def test_list_analytics_sdks_from_matches():
    matches = [
        {
            "sdk_name": "Google Firebase Analytics",
            "tracker_category": "analytics",
            "risk_level": "medium",
            "data_shared_with": "Google",
        },
        {
            "sdk_name": "Meta Audience Network",
            "tracker_category": "advertising",
            "risk_level": "high",
            "data_shared_with": "Meta",
        },
    ]
    result = list_analytics_sdks(matches)
    assert len(result) == 1
    assert result[0]["sdk_name"] == "Google Firebase Analytics"


def test_list_analytics_sdks_from_declared():
    result = list_analytics_sdks([], declared_sdks=["Mixpanel", "CustomLib"])
    assert len(result) == 1
    assert result[0]["sdk_name"] == "Mixpanel"


def test_excludes_high_risk_even_with_analytics_name():
    matches = [
        {
            "sdk_name": "Sketchy Analytics Ad Network",
            "tracker_category": "advertising",
            "risk_level": "high",
            "data_shared_with": "Ads Inc",
        }
    ]
    assert list_analytics_sdks(matches) == []
