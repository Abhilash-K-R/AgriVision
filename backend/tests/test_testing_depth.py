"""Deep integration, fuzzing, concurrency, rate-limit, and failover tests."""

import asyncio
import io
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from backend.app.core.config import settings
from backend.app.core.rate_limit import limiter
from backend.app.core.security import (
    detect_and_validate_mime,
    validate_and_strip_image,
)
from backend.app.db.database import get_db
from backend.app.services.inference import (
    get_inference_service,
    initialize_inference_service,
)
from backend.main import app
from fastapi import HTTPException
from httpx import ASGITransport, AsyncClient
from PIL import Image


def _make_image(
    fmt: str, mode: str = "RGB", size: tuple[int, int] = (128, 128)
) -> bytes:
    """Create in-memory image bytes in the specified Pillow format and color mode."""
    buf = io.BytesIO()
    color: int | tuple[int, ...] = (
        128 if mode == "L" else (40, 140, 40, 255) if mode == "RGBA" else (40, 140, 40)
    )
    Image.new(mode, size, color=color).save(buf, format=fmt)
    return buf.getvalue()


async def _ok_db_override():
    """Yield a mock database session that succeeds cleanly."""
    mock_session = AsyncMock()
    mock_session.add = MagicMock()
    mock_session.commit = AsyncMock()
    mock_session.rollback = AsyncMock()
    mock_session.scalar = AsyncMock(return_value=0)
    mock_result = MagicMock()
    mock_scalars = MagicMock()
    mock_scalars.all.return_value = []
    mock_result.scalars.return_value = mock_scalars
    mock_session.execute = AsyncMock(return_value=mock_result)
    yield mock_session


@pytest.fixture(autouse=True)
def _reset_test_state():
    """Ensure inference service, DB override, and rate-limiter buckets stay isolated."""
    initialize_inference_service()
    app.dependency_overrides[get_db] = _ok_db_override
    limiter.reset()
    yield
    limiter.reset()
    app.dependency_overrides.clear()


def test_boundary_zero_byte_and_truncated_headers_fail_safely() -> None:
    """Zero-byte payloads fail with 415 and corrupt JPEG payloads fail with 400."""
    with pytest.raises(HTTPException) as empty_exc:
        detect_and_validate_mime(b"")
    assert empty_exc.value.status_code == 415

    corrupt_jpeg = b"\xff\xd8\xff\xe0\x00\x10JFIF_CORRUPTED_TRUNCATED_BYTES"
    assert detect_and_validate_mime(corrupt_jpeg) == "image/jpeg"

    with pytest.raises(HTTPException) as corrupt_exc:
        validate_and_strip_image(corrupt_jpeg)
    assert corrupt_exc.value.status_code == 400
    assert "Malformed or corrupt image" in corrupt_exc.value.detail


def test_boundary_pixel_count_and_webp_rgba_grayscale_normalization() -> None:
    """Validate total pixel limits, WebP magic bytes, and RGBA/grayscale handling."""
    webp_bytes = _make_image("WEBP", mode="RGB", size=(100, 100))
    assert detect_and_validate_mime(webp_bytes) == "image/webp"
    sanitized_webp, w, h = validate_and_strip_image(webp_bytes)
    assert (w, h) == (100, 100)
    assert len(sanitized_webp) > 0

    # Grayscale and RGBA uploads should normalize to 3-channel RGB cleanly
    for mode in ("L", "RGBA"):
        png_bytes = _make_image("PNG", mode=mode, size=(64, 64))
        sanitized, _, _ = validate_and_strip_image(png_bytes)
        with Image.open(io.BytesIO(sanitized)) as parsed:
            assert parsed.mode == "RGB"

    # Total pixel ceiling enforcement:
    # 1) 150x100 = 15,000 > max_pixels=10,000 (between 1x and 2x hits explicit guard)
    mid_png = _make_image("PNG", mode="RGB", size=(150, 100))
    with pytest.raises(HTTPException) as pixel_exc:
        validate_and_strip_image(mid_png, max_dim=4096, max_pixels=10_000)
    assert pixel_exc.value.status_code == 400
    assert "pixel count" in pixel_exc.value.detail

    # 2) 200x200 = 40,000 > 2*max_pixels triggers Pillow DecompressionBombError guard
    bomb_png = _make_image("PNG", mode="RGB", size=(200, 200))
    with pytest.raises(HTTPException) as bomb_exc:
        validate_and_strip_image(bomb_png, max_dim=4096, max_pixels=10_000)
    assert bomb_exc.value.status_code == 400
    assert "decompression bomb" in bomb_exc.value.detail.lower()


@pytest.mark.asyncio
async def test_predict_rejects_oversized_and_corrupt_uploads() -> None:
    """Verify HTTP 413 on oversized files and HTTP 400 on corrupt image streams."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # 1. Corrupt JPEG passing magic bytes
        corrupt_jpeg = b"\xff\xd8\xff\xe0" + b"broken-body-payload" * 4
        resp_corrupt = await client.post(
            "/api/v1/predict",
            files={"image": ("corrupt.jpg", corrupt_jpeg, "image/jpeg")},
        )
        assert resp_corrupt.status_code == 400

        # 2. Oversized payload > max_image_size_bytes
        with patch.object(settings, "max_image_size_mb", 0):
            valid_png = _make_image("PNG")
            resp_big = await client.post(
                "/api/v1/predict",
                files={"image": ("large.png", valid_png, "image/png")},
            )
            assert resp_big.status_code == 413


@pytest.mark.asyncio
async def test_concurrent_predict_requests_preserve_isolation() -> None:
    """Multiple concurrent /predict calls complete cleanly with isolated request IDs."""
    # Disable rate limit briefly inside this test or use <=5 concurrent requests
    png_bytes = _make_image("PNG", size=(224, 224))
    transport = ASGITransport(app=app)

    async def _send(client: AsyncClient, idx: int):
        req_id = f"concurrent-req-{idx}"
        resp = await client.post(
            "/api/v1/predict",
            files={"image": (f"leaf_{idx}.png", png_bytes, "image/png")},
            headers={"X-Request-ID": req_id},
        )
        return req_id, resp

    async with AsyncClient(transport=transport, base_url="http://test") as client:
        results = await asyncio.gather(*[_send(client, i) for i in range(5)])

    for expected_id, resp in results:
        assert resp.status_code == 200
        assert resp.headers.get("X-Request-ID") == expected_id
        body = resp.json()
        assert "prediction_id" in body
        assert isinstance(body["rejected"], bool)


@pytest.mark.asyncio
async def test_rate_limiter_enforces_429_after_threshold() -> None:
    """Verify that /predict enforces 5/minute threshold by returning HTTP 429 on #6."""
    png_bytes = _make_image("PNG")
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        statuses = []
        for i in range(6):
            resp = await client.post(
                "/api/v1/predict",
                files={"image": (f"burst_{i}.png", png_bytes, "image/png")},
            )
            statuses.append(resp.status_code)

    assert statuses[:5] == [200, 200, 200, 200, 200]
    assert statuses[5] == 429


@pytest.mark.asyncio
async def test_production_database_failover_returns_503_and_degraded_health() -> None:
    """In production, DB outages yield 503 on read/write and degraded on /health."""

    async def _failing_db_override():
        broken = AsyncMock()
        broken.add = MagicMock()
        broken.execute = AsyncMock(side_effect=ConnectionRefusedError("Neon down"))
        broken.scalar = AsyncMock(side_effect=ConnectionRefusedError("Neon down"))
        broken.commit = AsyncMock(side_effect=ConnectionRefusedError("Neon down"))
        yield broken

    app.dependency_overrides[get_db] = _failing_db_override
    png_bytes = _make_image("PNG")

    with patch.object(settings, "environment", "production"):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            health_resp = await client.get("/api/v1/health")
            assert health_resp.status_code == 200
            health_data = health_resp.json()
            assert health_data["status"] == "degraded"
            assert health_data["database_connected"] is False
            assert health_data["database"]["latency_ms"] is None

            pred_resp = await client.post(
                "/api/v1/predict",
                files={"image": ("failover.png", png_bytes, "image/png")},
            )
            assert pred_resp.status_code == 503

            fb_resp = await client.post(
                "/api/v1/feedback",
                json={"prediction_id": "p-1", "is_correct": False},
            )
            assert fb_resp.status_code == 503

            hist_resp = await client.get("/api/v1/history")
            assert hist_resp.status_code == 503


@pytest.mark.asyncio
async def test_development_database_failover_falls_back_gracefully() -> None:
    """In development, DB outages log warnings and allow offline UI diagnosis."""

    async def _failing_db_override():
        broken = AsyncMock()
        broken.add = MagicMock()
        broken.execute = AsyncMock(side_effect=ConnectionRefusedError("No local DB"))
        broken.scalar = AsyncMock(side_effect=ConnectionRefusedError("No local DB"))
        broken.commit = AsyncMock(side_effect=ConnectionRefusedError("No local DB"))
        yield broken

    app.dependency_overrides[get_db] = _failing_db_override
    png_bytes = _make_image("PNG")

    with patch.object(settings, "environment", "development"):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            pred_resp = await client.post(
                "/api/v1/predict",
                files={"image": ("offline.png", png_bytes, "image/png")},
            )
            assert pred_resp.status_code == 200

            fb_resp = await client.post(
                "/api/v1/feedback",
                json={"prediction_id": "p-dev", "is_correct": True},
            )
            assert fb_resp.status_code == 201

            hist_resp = await client.get("/api/v1/history")
            assert hist_resp.status_code == 200
            assert hist_resp.json()["predictions"] == []


@pytest.mark.asyncio
async def test_predict_unknown_class_marks_rejected_safely() -> None:
    """Unexpected class string outside DiseaseClass enum triggers safe rejection."""
    svc = get_inference_service()
    png_bytes = _make_image("PNG")
    transport = ASGITransport(app=app)

    with patch.object(svc, "predict", return_value=("non_tomato_potato", 0.99)):
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post(
                "/api/v1/predict",
                files={"image": ("unknown.png", png_bytes, "image/png")},
            )
            assert resp.status_code == 200
            data = resp.json()
            assert data["rejected"] is True
            assert data["disease_class"] is None
