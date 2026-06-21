from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from api.services.analyzer import _resolve_analysis_status, start_app_analysis


@pytest.mark.asyncio
async def test_start_app_analysis_async_with_worker():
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
        patch("api.services.analyzer.enqueue_analysis", return_value="job-123"),
        patch("api.services.analyzer.settings") as mock_settings,
        patch("api.services.analyzer.redis_available", return_value=True),
        patch("api.services.analyzer.worker_available", return_value=True),
    ):
        mock_settings.environment = "production"
        result, defer_finalize = await start_app_analysis("com.example.app", mock_session, sync=False)

    mock_finalize.assert_not_called()
    assert defer_finalize is False
    assert result.analysis_status == "pending"


@pytest.mark.asyncio
async def test_start_app_analysis_deferred_in_development():
    mock_session = MagicMock()
    profile = MagicMock()
    profile.bundle_id = "com.example.app"

    response = MagicMock()
    response.analysis_status = "pending"

    with (
        patch("api.services.analyzer.bootstrap_app_analysis", new=AsyncMock(return_value=profile)),
        patch("api.services.analyzer.finalize_app_analysis", new=AsyncMock()) as mock_finalize,
        patch("api.services.analyzer.build_profile_response", new=AsyncMock(return_value=response)),
        patch("api.services.analyzer.enqueue_analysis") as mock_enqueue,
        patch("api.services.analyzer.settings") as mock_settings,
    ):
        mock_settings.environment = "development"
        result, defer_finalize = await start_app_analysis("com.example.app", mock_session, sync=False)

    mock_finalize.assert_not_called()
    mock_enqueue.assert_not_called()
    assert defer_finalize is True
    assert result.analysis_status == "pending"


@pytest.mark.asyncio
async def test_start_app_analysis_deferred_without_worker():
    mock_session = MagicMock()
    profile = MagicMock()
    profile.bundle_id = "com.example.app"

    response = MagicMock()
    response.analysis_status = "pending"

    with (
        patch("api.services.analyzer.bootstrap_app_analysis", new=AsyncMock(return_value=profile)),
        patch("api.services.analyzer.finalize_app_analysis", new=AsyncMock()) as mock_finalize,
        patch("api.services.analyzer.build_profile_response", new=AsyncMock(return_value=response)),
        patch("api.services.analyzer.enqueue_analysis") as mock_enqueue,
        patch("api.services.analyzer.settings") as mock_settings,
        patch("api.services.analyzer.redis_available", return_value=True),
        patch("api.services.analyzer.worker_available", return_value=False),
    ):
        mock_settings.environment = "production"
        result, defer_finalize = await start_app_analysis("com.example.app", mock_session, sync=False)

    mock_finalize.assert_not_called()
    mock_enqueue.assert_not_called()
    assert defer_finalize is True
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
        _, defer_finalize = await start_app_analysis("com.example.app", mock_session, sync=True)

    mock_finalize.assert_called_once()
    assert defer_finalize is False


def test_resolve_analysis_status_complete():
    assert _resolve_analysis_status("com.app", has_score=True, job_id="x") == "complete"


def test_resolve_analysis_status_pending():
    with patch("api.services.analyzer.get_analysis_job_status", return_value={"status": "queued"}):
        assert _resolve_analysis_status("com.app", has_score=False, job_id="x") == "pending"


def test_resolve_analysis_status_processing():
    with patch("api.services.analyzer.get_analysis_job_status", return_value={"status": "started"}):
        assert _resolve_analysis_status("com.app", has_score=False, job_id="x") == "processing"
