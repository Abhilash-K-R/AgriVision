"""Container production entrypoint script.

Optionally executes Alembic database migrations on startup and launches Uvicorn.
"""

import os
import sys

import uvicorn
from backend.app.core.config import settings
from backend.app.core.logging import get_logger, setup_logging

logger = get_logger("entrypoint")


def run_migrations() -> None:
    """Run Alembic database migrations if configured."""
    if os.getenv("RUN_MIGRATIONS", "true").lower() in ("true", "1", "yes"):
        logger.info("Executing database migrations with Alembic...")
        try:
            from alembic.config import Config

            from alembic import command

            alembic_cfg = Config("backend/alembic.ini")
            command.upgrade(alembic_cfg, "head")
            logger.info("Database migrations applied successfully.")
        except Exception as e:
            logger.warning(f"Database migration note: {e}")
            if settings.environment.lower() in ("production", "prod"):
                logger.error("FATAL: Failed to apply migrations in production.")
                sys.exit(1)


def main() -> None:
    """Launch production server."""
    setup_logging(settings.log_level, settings.log_format)
    run_migrations()

    port = int(os.getenv("PORT", "8000"))
    host = os.getenv("HOST", "0.0.0.0")
    workers = int(os.getenv("WEB_CONCURRENCY", "1"))

    logger.info(f"Starting Uvicorn server on {host}:{port} (workers={workers})...")
    uvicorn.run(
        "backend.main:app",
        host=host,
        port=port,
        workers=workers,
        log_config=None,
        access_log=False,
    )


if __name__ == "__main__":
    main()
