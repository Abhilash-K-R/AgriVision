"""Database connection and session management.

Provides async SQLAlchemy setup with connection pooling and fail-fast guarantees.
"""

from collections.abc import AsyncGenerator
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from backend.app.core.config import settings
from backend.app.core.logging import get_logger
from backend.app.db.models import Base
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

logger = get_logger(__name__)

_ASYNCPG_UNSUPPORTED_PARAMS = {"sslmode", "channel_binding"}


# Convert PostgreSQL URL to async format if needed
def get_async_database_url(url: str) -> str:
    """Convert standard PostgreSQL URL to asyncpg-compatible format."""
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql+asyncpg://", 1)
    elif url.startswith("postgresql://"):
        url = url.replace("postgresql://", "postgresql+asyncpg://", 1)

    if not url.startswith("postgresql+asyncpg://"):
        return url

    parts = urlsplit(url)
    if not parts.query:
        return url

    filtered = [
        (k, v)
        for k, v in parse_qsl(parts.query, keep_blank_values=True)
        if k not in _ASYNCPG_UNSUPPORTED_PARAMS
    ]
    return urlunsplit(
        (parts.scheme, parts.netloc, parts.path, urlencode(filtered), parts.fragment)
    )


def get_engine_kwargs() -> dict[str, Any]:
    """Build engine connection parameters and pool configuration.

    Uses NullPool for serverless endpoints (Neon with PgBouncer) and in development.
    Uses bounded QueuePool with health checks for persistent production instances.
    """
    kwargs: dict[str, Any] = {
        "echo": False,
        "future": True,
        "pool_pre_ping": settings.db_pool_pre_ping,
    }

    query_params = dict(parse_qsl(urlsplit(settings.database_url).query))
    ssl_mode = query_params.get("sslmode", "").lower()
    if ssl_mode in ("require", "verify-ca", "verify-full"):
        kwargs["connect_args"] = {"ssl": "require"}

    # Serverless Neon or local development without persistent sockets
    if "-pooler" in settings.database_url or settings.environment == "development":
        kwargs["poolclass"] = NullPool
    else:
        kwargs["pool_size"] = settings.db_pool_size
        kwargs["max_overflow"] = settings.db_max_overflow
        kwargs["pool_timeout"] = settings.db_pool_timeout
        kwargs["pool_recycle"] = settings.db_pool_recycle

    return kwargs


# Create async engine
DATABASE_URL = get_async_database_url(settings.database_url)
engine = create_async_engine(DATABASE_URL, **get_engine_kwargs())

# Create async session factory
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependency for getting database session.

    Yields async database session and ensures cleanup.
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def create_tables() -> None:
    """Create database tables if they don't exist.

    In production: Fails fast if the database cannot be connected.
    In development: Logs a warning and falls back gracefully to allow offline testing.
    """
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        logger.info("Database connection and schema verified successfully.")
    except Exception as e:
        if settings.environment == "production":
            logger.critical(
                f"FATAL: Production database connection failed: {e}. "
                "Failing fast to prevent silent data loss or service degradation."
            )
            raise RuntimeError(
                f"Production database connection failed: {e}. "
                "Verify Neon PostgreSQL connection string and Alembic migrations."
            ) from e
        logger.warning(
            f"Database connection skipped during startup: {e}. "
            "Running in local fallback mode without active PostgreSQL database."
        )


async def drop_tables() -> None:
    """Drop all database tables.

    WARNING: This destroys all data. Use only in development/testing.
    """
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
