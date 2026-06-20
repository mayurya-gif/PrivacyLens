from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from api.main import app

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
