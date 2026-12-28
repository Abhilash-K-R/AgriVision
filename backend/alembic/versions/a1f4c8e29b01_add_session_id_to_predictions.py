"""add session_id to predictions

Revision ID: a1f4c8e29b01
Revises: deb2644d33f5
Create Date: 2026-12-28 23:55:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "a1f4c8e29b01"
down_revision: str | Sequence[str] | None = "deb2644d33f5"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Add nullable indexed session_id column to predictions."""
    op.add_column(
        "predictions",
        sa.Column(
            "session_id",
            sa.String(length=64),
            nullable=True,
            comment="Anonymous browser session identifier for scoped history",
        ),
    )
    op.create_index(
        op.f("ix_predictions_session_id"),
        "predictions",
        ["session_id"],
        unique=False,
    )


def downgrade() -> None:
    """Remove session_id column and index from predictions."""
    op.drop_index(op.f("ix_predictions_session_id"), table_name="predictions")
    op.drop_column("predictions", "session_id")
