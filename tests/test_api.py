from datetime import UTC, datetime
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from api.main import app
from api.models.schemas import AnalyzedAppSummarySchema, AnalyzedAppsListSchema

client = TestClient(app)


def test_health():
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["version"] == "0.1.0"
    assert data["environment"] == "test"
    assert data["status"] in ("ok", "degraded", "unhealthy")
    assert "database" in data["checks"]
    assert "redis" in data["checks"]


def test_rate_limiting_registered():
    assert hasattr(app.state, "limiter")


def test_app_not_found_error_format():
    with patch("api.routers.apps.get_app_profile", new=AsyncMock(return_value=None)):
        resp = client.get("/apps/com.example.nonexistent.app.xyz")
    assert resp.status_code == 404
    data = resp.json()
    assert data["error"] == "not_found"
    assert "bundleId" in data


def test_list_analyzed_apps():
    mock_apps = AnalyzedAppsListSchema(
        apps=[
            AnalyzedAppSummarySchema(
                bundle_id="com.example.app",
                app_name="Example",
                developer_name="Dev",
                icon_url=None,
                category="Utilities",
                last_analyzed_at=datetime.now(UTC),
                overall_grade="B",
                overall_score=0.72,
                analysis_status="complete",
            )
        ],
        total=1,
    )
    with patch(
        "api.routers.apps.list_analyzed_apps",
        new=AsyncMock(return_value=(mock_apps.apps, mock_apps.total)),
    ):
        resp = client.get("/apps?limit=10")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 1
    assert data["apps"][0]["bundleId"] == "com.example.app"
    assert data["apps"][0]["overallGrade"] == "B"
