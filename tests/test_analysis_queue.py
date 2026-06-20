from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from api.services.analyzer import _resolve_analysis_status, start_app_analysis


@pytest.mark.asyncio
async def test_start_app_analysis_async():
    mock_session = MagicMock()
    profile = MagicMock()
    profile.bundle_id = "com.example.app"

    response = MagicMock()
    response.analysis_status = "pending"
    response.job_id = "job-123"

    with (
        patch("api.services.analyzer.bootstrap_app_analysis", new=AsyncMock(return_value=profile)),
        patch("api.services.analyzer.finalize_app_analysis", new=AsyncMock()) as mock_finalize,
        patch("api.services.analyzer.build_profile_response", new=AsyncMock(return_value=response)),
        patch("api.services.queue.enqueue_analysis", return_value="job-123"),
        patch("api.services.queue.redis_available", return_value=True),
    ):
        result = await start_app_analysis("com.example.app", mock_session, sync=False)

    mock_finalize.assert_not_called()
    assert result.analysis_status == "pending"


@pytest.mark.asyncio
async def test_start_app_analysis_sync():
    mock_session = MagicMock()
    profile = MagicMock()
    profile.bundle_id = "com.example.app"

    with (
        patch("api.services.analyzer.bootstrap_app_analysis", new=AsyncMock(return_value=profile)),
        patch("api.services.analyzer.finalize_app_analysis", new=AsyncMock()) as mock_finalize,
        patch("api.services.analyzer.build_profile_response", new=AsyncMock(return_value=MagicMock(analysis_status="complete"))),
    ):
        await start_app_analysis("com.example.app", mock_session, sync=True)

    mock_finalize.assert_called_once()


def test_resolve_analysis_status_complete():
    assert _resolve_analysis_status("com.app", has_score=True, job_id="x") == "complete"


def test_resolve_analysis_status_pending():
    with patch("api.services.analyzer.get_analysis_job_status", return_value={"status": "queued"}):
        assert _resolve_analysis_status("com.app", has_score=False, job_id="x") == "pending"


def test_resolve_analysis_status_processing():
    with patch("api.services.analyzer.get_analysis_job_status", return_value={"status": "started"}):
        assert _resolve_analysis_status("com.app", has_score=False, job_id="x") == "processing"
