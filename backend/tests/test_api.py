"""Integration tests for AgriVision backend API."""

from io import BytesIO
from unittest.mock import AsyncMock, MagicMock

import pytest
from backend.app.db.database import get_db
from backend.app.services.inference import initialize_inference_service
from backend.main import app
from httpx import ASGITransport, AsyncClient
from PIL import Image


def create_test_image_bytes(width: int = 224, height: int = 224) -> bytes:
    """Helper to generate in-memory PNG image bytes for tests."""
    buf = BytesIO()
    Image.new("RGB", (width, height), color=(50, 150, 50)).save(buf, format="PNG")
    return buf.getvalue()


async def override_get_db():
    """Mock database dependency for isolated unit/integration tests."""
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
def setup_test_environment():
    """Apply database override and ensure inference service is initialized."""
    initialize_inference_service()
    app.dependency_overrides[get_db] = override_get_db
    yield
    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_health_check():
    """Verify that the health endpoint returns a healthy response."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["model_loaded"] is True
    assert data["database_connected"] is True


@pytest.mark.asyncio
async def test_predict_endpoint_missing_file():
    """Verify that prediction requests without an image are rejected with 422."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.post("/api/v1/predict")
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_predict_endpoint_valid_image():
    """Verify end-to-end prediction with a synthetic leaf image."""
    img_bytes = create_test_image_bytes()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        files = {"image": ("test_leaf.png", img_bytes, "image/png")}
        response = await ac.post("/api/v1/predict", files=files)
    assert response.status_code == 200
    data = response.json()
    assert "prediction_id" in data
    assert "timestamp" in data
    assert "rejected" in data
    assert isinstance(data["rejected"], bool)


@pytest.mark.asyncio
async def test_feedback_endpoint_success():
    """Verify that valid feedback submission returns 201 Created."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        payload = {
            "prediction_id": "test-pred-1234",
            "is_correct": True,
            "notes": "Clear early blight symptoms",
        }
        response = await ac.post("/api/v1/feedback", json=payload)
    assert response.status_code == 201
    assert response.json()["message"] == "Feedback submitted successfully"


@pytest.mark.asyncio
async def test_feedback_endpoint_invalid_payload():
    """Verify that invalid feedback submissions return 422."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.post("/api/v1/feedback", json={})
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_history_endpoint_pagination():
    """Verify history endpoint returns paginated response structure."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.get("/api/v1/history?page=1&page_size=10")
    assert response.status_code == 200
    data = response.json()
    assert "predictions" in data
    assert "total_count" in data
    assert data["page"] == 1
    assert data["page_size"] == 10
