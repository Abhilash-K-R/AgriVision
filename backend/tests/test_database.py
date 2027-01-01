"""Tests for database engine, connection pooling, fail-fast, and data retention."""

from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from backend.app.core.config import settings
from backend.app.db.database import (
    create_tables,
    get_async_database_url,
    get_engine_kwargs,
)
from backend.app.db.retention import purge_old_records
from sqlalchemy.pool import NullPool


def test_get_async_database_url_conversion() -> None:
    """Verifies that postgresql URLs are correctly converted to asyncpg driver."""
    std_url = "postgresql://user:pass@localhost:5432/agrivision"
    async_url = get_async_database_url(std_url)
    assert async_url == "postgresql+asyncpg://user:pass@localhost:5432/agrivision"

    # Already async should remain untouched
    assert get_async_database_url(async_url) == async_url

    # Neon URLs strip asyncpg-unsupported sslmode/channel_binding query params
    neon_url = (
        "postgresql://user:pass@ep-cool-123-pooler.us-east-2.aws.neon.tech"
        "/neondb?sslmode=require&channel_binding=require"
    )
    assert get_async_database_url(neon_url) == (
        "postgresql+asyncpg://user:pass@ep-cool-123-pooler.us-east-2.aws.neon.tech/neondb"
    )

    with (
        patch.object(settings, "environment", "production"),
        patch.object(settings, "database_url", neon_url),
    ):
        neon_kwargs = get_engine_kwargs()
        assert neon_kwargs.get("poolclass") == NullPool
        assert neon_kwargs.get("connect_args") == {"ssl": "require"}

    # Other schemes should remain untouched
    sqlite_url = "sqlite+aiosqlite:///:memory:"
    assert get_async_database_url(sqlite_url) == sqlite_url


def test_get_engine_kwargs_configuration() -> None:
    """Verifies that pool configuration selects proper pooling strategy."""
    # Development environment defaults to NullPool
    kwargs = get_engine_kwargs()
    assert kwargs["pool_pre_ping"] is True
    assert kwargs.get("poolclass") == NullPool

    # Production with persistent Postgres
    with (
        patch.object(settings, "environment", "production"),
        patch.object(
            settings,
            "database_url",
            "postgresql://user:pass@db.example.com/agrivision",
        ),
    ):
        prod_kwargs = get_engine_kwargs()
        assert prod_kwargs["pool_pre_ping"] is True
        assert "poolclass" not in prod_kwargs
        assert prod_kwargs["pool_size"] == settings.db_pool_size
        assert prod_kwargs["max_overflow"] == settings.db_max_overflow


@pytest.mark.asyncio
async def test_create_tables_fail_fast_in_production() -> None:
    """Verifies that prod DB connection failures fail fast with RuntimeError."""
    mock_engine = MagicMock()
    mock_engine.begin.side_effect = ConnectionRefusedError("Database unreachable")

    with (
        patch("backend.app.db.database.engine", mock_engine),
        patch.object(settings, "environment", "production"),
    ):
        with pytest.raises(RuntimeError) as exc_info:
            await create_tables()
        assert "Production database connection failed" in str(exc_info.value)


@pytest.mark.asyncio
async def test_create_tables_graceful_fallback_in_development() -> None:
    """Verifies dev DB failures log warning and do not raise."""
    mock_engine = MagicMock()
    mock_engine.begin.side_effect = ConnectionRefusedError("Database unreachable")

    with (
        patch("backend.app.db.database.engine", mock_engine),
        patch.object(settings, "environment", "development"),
    ):
        # Should not raise
        await create_tables()


@pytest.mark.asyncio
async def test_data_retention_purge_records() -> None:
    """Verifies purge_old_records deletes predictions and feedback older than cutoff."""
    mock_session = AsyncMock()

    # Mock execute return values for prediction delete and feedback delete
    mock_pred_result = MagicMock()
    mock_pred_result.rowcount = 42

    mock_fb_result = MagicMock()
    mock_fb_result.rowcount = 15

    mock_session.execute.side_effect = [mock_pred_result, mock_fb_result]

    result = await purge_old_records(mock_session, days=90)

    assert result["purged_predictions"] == 42
    assert result["purged_feedback"] == 15
    assert result["retention_days"] == 90
    assert "cutoff_timestamp" in result

    # Check cutoff date is roughly 90 days ago
    cutoff = datetime.fromisoformat(result["cutoff_timestamp"])
    expected_cutoff = datetime.now(timezone.utc) - timedelta(days=90)
    assert abs((cutoff - expected_cutoff).total_seconds()) < 5

    # Check commit was invoked
    mock_session.commit.assert_awaited_once()


def test_alembic_revision_importable() -> None:
    """Verifies that the initial and session Alembic migration revisions are valid."""
    import importlib

    mod = importlib.import_module(
        "backend.alembic.versions.deb2644d33f5_create_predictions_and_feedback_tables_"
    )
    assert mod.revision == "deb2644d33f5"
    assert callable(mod.upgrade)
    assert callable(mod.downgrade)

    mod_session = importlib.import_module(
        "backend.alembic.versions.a1f4c8e29b01_add_session_id_to_predictions"
    )
    assert mod_session.revision == "a1f4c8e29b01"
    assert mod_session.down_revision == "deb2644d33f5"
    assert callable(mod_session.upgrade)
    assert callable(mod_session.downgrade)


async def test_session_scoped_history_isolation() -> None:
    """Verify /history filters by X-Session-ID and preserves unfiltered fallback."""
    from io import BytesIO
    from unittest.mock import patch

    from backend.app.api.router import _sanitize_session_id
    from backend.app.db.database import get_db
    from backend.app.db.models import Prediction as PredictionModel
    from backend.main import app
    from httpx import ASGITransport, AsyncClient
    from PIL import Image

    assert _sanitize_session_id("session-alpha-1234") == "session-alpha-1234"
    assert _sanitize_session_id("bad value!") is None
    assert _sanitize_session_id("short") is None

    stored: list[PredictionModel] = []

    class FakeScalarResult:
        def __init__(self, rows: list[PredictionModel]) -> None:
            self._rows = rows

        def all(self) -> list[PredictionModel]:
            return self._rows

    class FakeExecuteResult:
        def __init__(self, rows: list[PredictionModel]) -> None:
            self._rows = rows

        def scalars(self) -> FakeScalarResult:
            return FakeScalarResult(self._rows)

    class FakeAsyncSession:
        def add(self, obj: object) -> None:
            if isinstance(obj, PredictionModel):
                stored.append(obj)

        async def commit(self) -> None:
            return None

        def _filter_rows(self, stmt: object) -> list[PredictionModel]:
            compiled = str(stmt.compile(compile_kwargs={"literal_binds": True}))  # type: ignore[attr-defined]
            for row in stored:
                if row.session_id and f"'{row.session_id}'" in compiled:
                    return [r for r in stored if r.session_id == row.session_id]
            return list(reversed(stored))

        async def scalar(self, stmt: object) -> int:
            return len(self._filter_rows(stmt))

        async def execute(self, stmt: object) -> FakeExecuteResult:
            return FakeExecuteResult(self._filter_rows(stmt))

    fake_db = FakeAsyncSession()

    async def override_get_db():
        yield fake_db

    buf = BytesIO()
    Image.new("RGB", (64, 64), (40, 140, 40)).save(buf, format="JPEG")
    img_bytes = buf.getvalue()

    app.dependency_overrides[get_db] = override_get_db
    try:
        with (
            patch(
                "backend.app.services.inference.InferenceService.predict",
                return_value=("healthy", 0.95),
            ),
            patch(
                "backend.app.services.inference.InferenceService.get_all_probabilities",
                return_value={"healthy": 0.95},
            ),
        ):
            async with AsyncClient(
                transport=ASGITransport(app=app), base_url="http://test"
            ) as client:
                r1 = await client.post(
                    "/api/v1/predict",
                    files={"image": ("leaf.jpg", img_bytes, "image/jpeg")},
                    headers={"X-Session-ID": "session-alpha-1234"},
                )
                assert r1.status_code == 200

                r2 = await client.post(
                    "/api/v1/predict",
                    files={"image": ("leaf.jpg", img_bytes, "image/jpeg")},
                    headers={"X-Session-ID": "session-beta-5678"},
                )
                assert r2.status_code == 200

                h_alpha = await client.get(
                    "/api/v1/history",
                    headers={"X-Session-ID": "session-alpha-1234"},
                )
                assert h_alpha.status_code == 200
                assert h_alpha.json()["total_count"] == 1
                assert (
                    h_alpha.json()["predictions"][0]["prediction_id"]
                    == r1.json()["prediction_id"]
                )

                h_all = await client.get("/api/v1/history")
                assert h_all.status_code == 200
                assert h_all.json()["total_count"] == 2
    finally:
        app.dependency_overrides.clear()
        from backend.app.core.rate_limit import limiter

        limiter.reset()


async def test_dev_fallback_rolls_back_dirty_session() -> None:
    """Verify dev fallback calls db.rollback() to avoid PendingRollbackError."""
    from io import BytesIO
    from unittest.mock import AsyncMock, MagicMock, patch

    from backend.app.db.database import get_db
    from backend.main import app
    from httpx import ASGITransport, AsyncClient
    from PIL import Image

    failing_session = MagicMock()
    failing_session.add = MagicMock()
    failing_session.commit = AsyncMock(
        side_effect=RuntimeError("password authentication failed for user")
    )
    failing_session.rollback = AsyncMock()

    async def override_get_db():
        yield failing_session

    buf = BytesIO()
    Image.new("RGB", (64, 64), (40, 140, 40)).save(buf, format="JPEG")
    img_bytes = buf.getvalue()

    app.dependency_overrides[get_db] = override_get_db
    try:
        with (
            patch(
                "backend.app.services.inference.InferenceService.predict",
                return_value=("healthy", 0.95),
            ),
            patch(
                "backend.app.services.inference.InferenceService.get_all_probabilities",
                return_value={"healthy": 0.95},
            ),
        ):
            async with AsyncClient(
                transport=ASGITransport(app=app), base_url="http://test"
            ) as client:
                res = await client.post(
                    "/api/v1/predict",
                    files={"image": ("leaf.jpg", img_bytes, "image/jpeg")},
                )
                assert res.status_code == 200
                failing_session.rollback.assert_awaited_once()
    finally:
        app.dependency_overrides.clear()
        from backend.app.core.rate_limit import limiter

        limiter.reset()
