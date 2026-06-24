import pytest

from api.models.app_profile import TrackerEntry
from api.services.consistency import check_discrepancies, cross_reference_sdks
from api.services.tracker_db import categorize_ddg, risk_from_category


class FakeResult:
    def __init__(self, items):
        self._items = items

    def scalars(self):
        return self

    def all(self):
        return self._items

    def first(self):
        return self._items[0] if self._items else None

    def scalar_one_or_none(self):
        return self._items[0] if self._items else None


class FakeSession:
    def __init__(self, trackers: list[TrackerEntry]):
        self.trackers = trackers

    async def execute(self, _query):
        return FakeResult(self.trackers)


@pytest.mark.asyncio
async def test_cross_reference_sdks_by_name():
    trackers = [
        TrackerEntry(
            id=1,
            name="Google Firebase Analytics",
            code_signature="com.google.firebase.analytics",
            category="analytics",
            risk_level="medium",
            aliases=["FirebaseAnalytics"],
        )
    ]
    db = FakeSession(trackers)

    matches = await cross_reference_sdks(["FirebaseAnalytics"], db)
    assert len(matches) == 1
    assert matches[0]["data_shared_with"] == "Google Firebase Analytics"
    assert matches[0]["risk_level"] == "medium"


@pytest.mark.asyncio
async def test_cross_reference_sdks_by_domain():
    trackers = [
        TrackerEntry(
            id=1,
            name="Meta",
            domains=["facebook.com"],
            category="advertising",
            risk_level="high",
        )
    ]
    db = FakeSession(trackers)

    matches = await cross_reference_sdks([], db, tracking_domains=["facebook.com"])
    assert len(matches) == 1
    assert matches[0]["data_shared_with"] == "Meta"


@pytest.mark.asyncio
async def test_check_discrepancies_undisclosed_sdk():
    discs = await check_discrepancies(
        nutrition_label={"is_tracking": False, "data_types": {}, "declared_sdks": []},
        policy_signals={"sells_data": False},
        sdk_matches=[
            {
                "sdk_name": "com.appsflyer.sdk",
                "risk_level": "high",
                "data_shared_with": "AppsFlyer",
            }
        ],
    )
    assert any(d["flag_type"] == "undisclosed_sdk" for d in discs)
    assert any(d["severity"] == "critical" for d in discs)


def test_ddg_categorization():
    assert categorize_ddg(["Advertising"], fingerprinting=0) == "advertising"
    assert categorize_ddg([], fingerprinting=3) == "fingerprinting"
    assert risk_from_category([], fingerprinting=3) == "high"
