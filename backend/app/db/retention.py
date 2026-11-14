"""Data retention and automated record cleanup.

Purges historical prediction and feedback metadata older than the configured
retention threshold (default: 90 days) to enforce data minimization, protect
farmer privacy, and prevent unbounded database growth.
"""

from datetime import datetime, timedelta, timezone
from typing import Any, cast

from backend.app.core.config import settings
from backend.app.core.logging import get_logger
from backend.app.db.models import Feedback, Prediction
from sqlalchemy import delete
from sqlalchemy.engine import CursorResult
from sqlalchemy.ext.asyncio import AsyncSession

logger = get_logger(__name__)


async def purge_old_records(
    session: AsyncSession,
    days: int | None = None,
) -> dict[str, Any]:
    """Purge prediction and feedback records older than retention threshold.

    Args:
        session: Active async database session.
        days: Retention window in days. If None, uses settings.data_retention_days.

    Returns:
        Dictionary with count of purged records and cutoff timestamp.
    """
    retention_days = days if days is not None else settings.data_retention_days
    cutoff_time = datetime.now(timezone.utc) - timedelta(days=retention_days)

    logger.info(
        f"Starting data retention purge for records older than {retention_days} days "
        f"(cutoff: {cutoff_time.isoformat()})"
    )

    try:
        # Cascade deletion handles feedback tied to predictions
        # 1. Delete predictions older than cutoff
        pred_stmt = (
            delete(Prediction)
            .where(Prediction.timestamp < cutoff_time)
        )
        pred_result = await session.execute(pred_stmt)
        cursor_pred = cast(CursorResult[Any], pred_result)
        purged_predictions = (
            cursor_pred.rowcount if cursor_pred.rowcount is not None else 0
        )

        # 2. Delete any orphaned feedback older than cutoff
        fb_stmt = (
            delete(Feedback)
            .where(Feedback.timestamp < cutoff_time)
        )
        fb_result = await session.execute(fb_stmt)
        cursor_fb = cast(CursorResult[Any], fb_result)
        purged_feedback = (
            cursor_fb.rowcount if cursor_fb.rowcount is not None else 0
        )

        await session.commit()


        logger.info(
            f"Data retention purge completed: {purged_predictions} predictions "
            f"and {purged_feedback} feedback entries removed."
        )

        return {
            "purged_predictions": purged_predictions,
            "purged_feedback": purged_feedback,
            "retention_days": retention_days,
            "cutoff_timestamp": cutoff_time.isoformat(),
        }
    except Exception as e:
        await session.rollback()
        logger.error(f"Data retention purge failed: {e}")
        raise
