from unittest.mock import AsyncMock, patch

from api.models.schemas import RiskScoreSchema


def test_score_history_endpoint(client):
    mock_scores = [
        RiskScoreSchema(
            overall_grade="B",
            overall_score=0.72,
            collection_score=0.7,
            sharing_score=0.75,
            consistency_score=0.71,
            high_risk_sdks=1,
            sells_data=False,
        ),
        RiskScoreSchema(
            overall_grade="A",
            overall_score=0.88,
            collection_score=0.9,
            sharing_score=0.85,
            consistency_score=0.89,
            high_risk_sdks=0,
            sells_data=False,
        ),
    ]

    with (
        patch("api.routers.scores.get_app_profile", new=AsyncMock(return_value=object())),
        patch("api.routers.scores.get_score_history", new=AsyncMock(return_value=mock_scores)),
    ):
        resp = client.get("/apps/com.example.app/scores/history")

    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 2
    assert data[0]["overallGrade"] == "B"
    assert data[1]["overallGrade"] == "A"


def test_score_history_not_found(client):
    with patch("api.routers.scores.get_app_profile", new=AsyncMock(return_value=None)):
        resp = client.get("/apps/com.example.missing/scores/history")
    assert resp.status_code == 404
    assert resp.json()["error"] == "not_found"
