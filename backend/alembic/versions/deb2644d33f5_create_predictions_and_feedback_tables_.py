"""create_predictions_and_feedback_tables_with_indexes

Revision ID: deb2644d33f5
Revises:
Create Date: 2026-11-14 11:46:40.942075

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "deb2644d33f5"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade database schema with predictions, feedback, and indexes."""
    op.create_table(
        "predictions",
        sa.Column(
            "id",
            sa.String(length=36),
            nullable=False,
            comment="Unique prediction ID",
        ),
        sa.Column(
            "disease_class",
            sa.String(length=50),
            nullable=True,
            comment="Predicted disease class",
        ),
        sa.Column(
            "confidence",
            sa.Float(),
            nullable=True,
            comment="Confidence score 0.0-1.0",
        ),
        sa.Column(
            "rejected",
            sa.Boolean(),
            nullable=False,
            default=False,
            comment="Whether prediction was rejected",
        ),
        sa.Column(
            "rejection_reason",
            sa.String(length=200),
            nullable=True,
            comment="Reason for rejection",
        ),
        sa.Column(
            "care_advice",
            sa.Text(),
            nullable=True,
            comment="Treatment advice provided",
        ),
        sa.Column(
            "timestamp",
            sa.DateTime(timezone=True),
            nullable=False,
            comment="Prediction timestamp",
        ),
        sa.Column(
            "image_hash",
            sa.String(length=64),
            nullable=True,
            comment="SHA-256 hash of image for deduplication",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_predictions_disease_class"),
        "predictions",
        ["disease_class"],
        unique=False,
    )
    op.create_index(
        op.f("ix_predictions_rejected"),
        "predictions",
        ["rejected"],
        unique=False,
    )
    op.create_index(
        op.f("ix_predictions_timestamp"),
        "predictions",
        ["timestamp"],
        unique=False,
    )
    op.create_index(
        op.f("ix_predictions_image_hash"),
        "predictions",
        ["image_hash"],
        unique=False,
    )
    op.create_index(
        "ix_predictions_timestamp_desc",
        "predictions",
        [sa.text("timestamp DESC")],
        unique=False,
    )

    op.create_table(
        "feedback",
        sa.Column(
            "id",
            sa.String(length=36),
            nullable=False,
            comment="Unique feedback ID",
        ),
        sa.Column(
            "prediction_id",
            sa.String(length=36),
            nullable=False,
            comment="Reference to prediction",
        ),
        sa.Column(
            "is_correct",
            sa.Boolean(),
            nullable=False,
            comment="Whether farmer believes prediction was correct",
        ),
        sa.Column(
            "notes",
            sa.Text(),
            nullable=True,
            comment="Optional farmer notes",
        ),
        sa.Column(
            "timestamp",
            sa.DateTime(timezone=True),
            nullable=False,
            comment="Feedback timestamp",
        ),
        sa.ForeignKeyConstraint(
            ["prediction_id"],
            ["predictions.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_feedback_prediction_id"),
        "feedback",
        ["prediction_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_feedback_timestamp"),
        "feedback",
        ["timestamp"],
        unique=False,
    )


def downgrade() -> None:
    """Downgrade schema by dropping feedback and predictions tables."""
    op.drop_index(op.f("ix_feedback_timestamp"), table_name="feedback")
    op.drop_index(op.f("ix_feedback_prediction_id"), table_name="feedback")
    op.drop_table("feedback")
    op.drop_index("ix_predictions_timestamp_desc", table_name="predictions")
    op.drop_index(op.f("ix_predictions_image_hash"), table_name="predictions")
    op.drop_index(op.f("ix_predictions_timestamp"), table_name="predictions")
    op.drop_index(op.f("ix_predictions_rejected"), table_name="predictions")
    op.drop_index(op.f("ix_predictions_disease_class"), table_name="predictions")
    op.drop_table("predictions")

