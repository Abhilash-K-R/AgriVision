"""Tests for structured JSON logging, tracing, metrics, and error handling."""

import json
import logging
from unittest.mock import AsyncMock

import pytest
from backend.app.core.logging import JSONFormatter, setup_logging
from backend.app.core.metrics import metrics_collector
from backend.app.db.database import get_db
from backend.main import app
from httpx import ASGITransport, AsyncClient


def test_json_formatter_outputs_valid_json() -> None:
    """Verify that JSONFormatter produces valid single-line JSON log strings."""
    formatter = JSONFormatter()
    record = logging.LogRecord(
        name="test_logger",
        level=logging.INFO,
        pathname="test.py",
        lineno=10,
        msg="Test message with id=%s",
        args=(42,),
        exc_info=None,
    )
    record.request_id = "test-req-123"

    formatted = formatter.format(record)
    parsed = json.loads(formatted)

    assert parsed["level"] == "INFO"
    assert parsed["logger"] == "test_logger"
    assert parsed["message"] == "Test message with id=42"
    assert parsed["request_id"] == "test-req-123"
    assert "timestamp" in parsed


def test_setup_logging_configures_formatter() -> None:
    """Verify that setup_logging configures root logger without error."""
    setup_logging(log_level="DEBUG", log_format="json")
    root = logging.getLogger()
    assert len(root.handlers) >= 1
    assert isinstance(root.handlers[0].formatter, JSONFormatter)

    # Test text fallback and restore
    setup_logging(log_level="INFO", log_format="text")
    assert not isinstance(root.handlers[0].formatter, JSONFormatter)
    setup_logging(log_level="INFO", log_format="json")


@pytest.mark.asyncio
async def test_request_id_middleware_preserves_and_generates() -> None:
    """Verify that RequestIdMiddleware propagates or generates X-Request-ID."""
    mock_db = AsyncMock()
    app.dependency_overrides[get_db] = lambda: mock_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Case 1: Client sends custom request ID
        headers = {"X-Request-ID": "custom-uuid-456"}
        resp = await client.get("/api/v1/health", headers=headers)
        assert resp.status_code == 200
        assert resp.headers.get("X-Request-ID") == "custom-uuid-456"

        # Case 2: Server generates fresh request ID
        resp2 = await client.get("/api/v1/health")
        assert resp2.status_code == 200
        generated_id = resp2.headers.get("X-Request-ID")
        assert generated_id is not None
        assert len(generated_id) > 10

    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_unhandled_exception_handler_sanitizes_errors() -> None:
    """Verify that unhandled 500 errors are caught, logged, and sanitized."""

    @app.get("/api/v1/test-error-trigger")
    async def trigger_error() -> None:
        raise RuntimeError("Secret database crash")

    try:
        transport = ASGITransport(app=app, raise_app_exceptions=False)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            headers = {"X-Request-ID": "req-crash-999"}
            resp = await client.get("/api/v1/test-error-trigger", headers=headers)
            assert resp.status_code == 500
            data = resp.json()
            assert data["error_code"] == "INTERNAL_SERVER_ERROR"
            assert data["request_id"] == "req-crash-999"
            assert "Secret database crash" not in data["detail"]
            assert resp.headers.get("X-Request-ID") == "req-crash-999"
    finally:
        # Clean up temporary test route so it does not pollute other test suites
        app.routes[:] = [
            r
            for r in app.routes
            if getattr(r, "path", None) != "/api/v1/test-error-trigger"
        ]


@pytest.mark.asyncio
async def test_health_endpoint_returns_extended_observability() -> None:
    """Verify that /health reports uptime, model, and database telemetry."""
    mock_db = AsyncMock()
    app.dependency_overrides[get_db] = lambda: mock_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/api/v1/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] in ("healthy", "degraded")
        assert "uptime_seconds" in data
        assert data["version"] == "1.0.0"
        assert "environment" in data
        assert data["model_loaded"] is True
        assert data["model"]["loaded"] is True
        assert data["model"]["architecture"] == "MobileNetV2 (10-class)"

    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_metrics_endpoint_reports_throughput() -> None:
    """Verify that /metrics exposes operational counters and latency."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Pre-seed metrics
        metrics_collector.record_request(200)
        metrics_collector.record_prediction(rejected=False, latency_ms=45.2)
        metrics_collector.record_prediction(rejected=True, latency_ms=48.1)
        metrics_collector.record_feedback()

        resp = await client.get("/api/v1/metrics")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total_requests"] >= 1
        assert data["predictions_total"] >= 2
        assert data["predictions_accepted"] >= 1
        assert data["predictions_rejected"] >= 1
        assert data["feedback_submissions"] >= 1
        assert "uptime_seconds" in data
        assert "status_codes" in data
        assert data["avg_inference_latency_ms"] > 0
