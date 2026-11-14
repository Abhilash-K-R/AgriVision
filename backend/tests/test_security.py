"""Unit and integration tests for security hardening and upload sanitization."""

import io
from unittest.mock import AsyncMock, MagicMock

import pytest
from backend.app.core.security import (
    detect_and_validate_mime,
    validate_and_strip_image,
)
from backend.app.db.database import get_db
from backend.app.services.inference import initialize_inference_service
from backend.main import app
from fastapi import HTTPException
from httpx import ASGITransport, AsyncClient
from PIL import Image


def create_sample_png(width: int = 100, height: int = 100) -> bytes:
    """Helper to generate clean in-memory PNG bytes."""
    buf = io.BytesIO()
    Image.new("RGB", (width, height), color=(30, 100, 30)).save(buf, format="PNG")
    return buf.getvalue()


def create_sample_jpeg(width: int = 100, height: int = 100) -> bytes:
    """Helper to generate clean in-memory JPEG bytes."""
    buf = io.BytesIO()
    Image.new("RGB", (width, height), color=(40, 120, 40)).save(buf, format="JPEG")
    return buf.getvalue()


async def override_get_db_mock():
    """Mock DB session for isolated security tests."""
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
def setup_security_tests():
    """Configure app overrides."""
    initialize_inference_service()
    app.dependency_overrides[get_db] = override_get_db_mock
    yield
    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_owasp_security_headers_present():
    """Verify that all responses include strict OWASP defense headers."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.get("/api/v1/health")

    assert response.status_code == 200
    headers = response.headers
    assert headers.get("X-Content-Type-Options") == "nosniff"
    assert headers.get("X-Frame-Options") == "DENY"
    assert headers.get("X-XSS-Protection") == "1; mode=block"
    assert "strict-origin" in headers.get("Referrer-Policy", "")
    assert "camera=(self)" in headers.get("Permissions-Policy", "")


def test_magic_byte_validation_accepts_valid_formats():
    """Verify that genuine JPEG and PNG magic bytes are accepted."""
    jpeg_bytes = create_sample_jpeg()
    png_bytes = create_sample_png()

    assert detect_and_validate_mime(jpeg_bytes) == "image/jpeg"
    assert detect_and_validate_mime(png_bytes) == "image/png"


def test_magic_byte_validation_rejects_forged_extension():
    """Verify that executable or script payloads disguised as images are rejected."""
    fake_jpeg = b"#!/bin/bash\necho 'malicious executable payload'\n"
    with pytest.raises(HTTPException) as exc_info:
        detect_and_validate_mime(fake_jpeg)

    assert exc_info.value.status_code == 415
    assert "Unsupported file type" in exc_info.value.detail


@pytest.mark.asyncio
async def test_predict_endpoint_rejects_fake_image_mime():
    """Verify that /predict returns HTTP 415 when uploaded file header is invalid."""
    fake_bytes = b"This is a text file masquerading as leaf.jpg"
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        files = {"image": ("leaf.jpg", fake_bytes, "image/jpeg")}
        response = await ac.post("/api/v1/predict", files=files)

    assert response.status_code == 415
    assert "Unsupported file type" in response.json()["detail"]


def test_validate_and_strip_rejects_oversized_dimensions():
    """Verify that dimensions exceeding 4096px trigger HTTP 400."""
    oversized = Image.new("RGB", (5000, 100), color=(0, 0, 0))
    buf = io.BytesIO()
    oversized.save(buf, format="PNG")

    with pytest.raises(HTTPException) as exc_info:
        validate_and_strip_image(buf.getvalue(), max_dim=4096)

    assert exc_info.value.status_code == 400
    assert "exceeds maximum allowed boundary" in exc_info.value.detail


def test_exif_gps_metadata_is_stripped():
    """Verify camera EXIF and GPS tags are completely purged from image."""
    img = Image.new("RGB", (200, 200), color=(50, 150, 50))
    # Create raw image and inject dummy EXIF
    exif = img.getexif()
    exif[0x010E] = "Farm Tomato Field 4"  # ImageDescription
    exif[0x010F] = "Nikon Camera"  # Make

    buf = io.BytesIO()
    img.save(buf, format="JPEG", exif=exif)
    raw_with_exif = buf.getvalue()

    # Confirm raw has EXIF
    raw_img = Image.open(io.BytesIO(raw_with_exif))
    assert bool(raw_img.getexif()) is True

    # Sanitize image
    sanitized_bytes, w, h = validate_and_strip_image(raw_with_exif)
    assert w == 200
    assert h == 200

    # Verify sanitized image has NO EXIF
    clean_img = Image.open(io.BytesIO(sanitized_bytes))
    clean_exif = clean_img.getexif()
    assert len(clean_exif) == 0 or not bool(clean_exif)
