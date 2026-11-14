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
    """Verifies that the initial Alembic migration revision is syntactically valid."""
    import importlib

    mod = importlib.import_module(
        "backend.alembic.versions.deb2644d33f5_create_predictions_and_feedback_tables_"
    )
    assert mod.revision == "deb2644d33f5"
    assert callable(mod.upgrade)
    assert callable(mod.downgrade)

