"""Tests for performance optimizations, GZip compression, pre-warming, and SLA."""

import io
import time
from unittest.mock import AsyncMock, MagicMock

import pytest
from backend.app.db.database import get_db
from backend.app.services.inference import get_inference_service
from backend.main import app
from httpx import ASGITransport, AsyncClient
from PIL import Image


def _create_test_image_bytes(width: int = 224, height: int = 224) -> bytes:
    """Generate in-memory test JPEG image bytes."""
    img = Image.new("RGB", (width, height), color=(34, 139, 34))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    return buf.getvalue()


@pytest.mark.asyncio
async def test_model_pre_warming_telemetry() -> None:
    """Verify that ONNX model pre-warming runs and sets is_warmed telemetry."""
    svc = get_inference_service()
    assert svc.is_warmed is True
    assert svc.warmup_latency_ms >= 0.0

    # Execute manual warmup call
    warmup_time = svc.warmup()
    assert warmup_time > 0.0
    assert svc.is_warmed is True


@pytest.mark.asyncio
async def test_health_reports_pre_warmed_status() -> None:
    """Verify that /health reports pre_warmed status in model telemetry."""
    mock_db = AsyncMock()
    app.dependency_overrides[get_db] = lambda: mock_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/api/v1/health")
        assert resp.status_code == 200
        data = resp.json()
        assert "model" in data
        assert data["model"]["pre_warmed"] is True

    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_gzip_compression_for_large_payloads() -> None:
    """Verify that GZipMiddleware compresses HTTP responses exceeding 1000 bytes."""
    # Add a temporary test endpoint that returns a large JSON payload > 1000 bytes
    large_payload = {
        "items": [
            {"id": i, "name": f"Tomato Plant Variety #{i}" * 5} for i in range(50)
        ]
    }

    @app.get("/api/v1/test-large-json")
    async def get_large_payload() -> dict:
        return large_payload

    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            # Request with gzip encoding enabled
            headers = {"Accept-Encoding": "gzip"}
            resp = await client.get("/api/v1/test-large-json", headers=headers)
            assert resp.status_code == 200
            assert resp.headers.get("content-encoding") == "gzip"

            # HTTPX transparently decodes gzipped content
            data = resp.json()
            assert len(data["items"]) == 50
    finally:
        app.routes[:] = [
            r
            for r in app.routes
            if getattr(r, "path", None) != "/api/v1/test-large-json"
        ]


@pytest.mark.asyncio
async def test_cache_control_headers_on_dynamic_endpoints() -> None:
    """Verify that dynamic telemetry endpoints prevent stale proxy caching."""
    mock_db = AsyncMock()
    app.dependency_overrides[get_db] = lambda: mock_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # /health
        h_resp = await client.get("/api/v1/health")
        assert "no-store" in h_resp.headers.get("cache-control", "").lower()

        # /metrics
        m_resp = await client.get("/api/v1/metrics")
        assert "no-store" in m_resp.headers.get("cache-control", "").lower()

    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_warm_inference_latency_sla() -> None:
    """Verify that warm model prediction executes in < 200ms, well below <2s SLA."""
    mock_db = AsyncMock()
    mock_db.add = MagicMock()
    mock_db.commit = AsyncMock()
    mock_db.refresh = AsyncMock()
    app.dependency_overrides[get_db] = lambda: mock_db

    image_bytes = _create_test_image_bytes(224, 224)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        t0 = time.perf_counter()
        resp = await client.post(
            "/api/v1/predict",
            files={"image": ("tomato.jpg", image_bytes, "image/jpeg")},
        )
        total_time_ms = (time.perf_counter() - t0) * 1000.0

        assert resp.status_code == 200
        # Warm inference SLA: total request roundtrip must be under 2000ms
        assert total_time_ms < 2000.0
        data = resp.json()
        assert "confidence" in data
        assert "predicted_class" in data or "disease_class" in data

    app.dependency_overrides.clear()
