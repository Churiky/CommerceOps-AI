"""AI predictions history table

Revision ID: 0003_ai_predictions
Revises: 0002_core_commerce_ticketing
Create Date: 2026-12-12
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0003_ai_predictions"
down_revision: Union[str, Sequence[str], None] = "0002_core_commerce_ticketing"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "ai_predictions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("ticket_id", sa.Uuid(), nullable=False),
        sa.Column("model_name", sa.String(length=100), nullable=False),
        sa.Column("model_version", sa.String(length=100), nullable=False),
        sa.Column("prediction_type", sa.String(length=30), nullable=False),
        sa.Column("predicted_label", sa.String(length=50), nullable=False),
        sa.Column("prediction_metadata", sa.JSON(), nullable=True),
        sa.Column("manual_reviewed", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("reviewed_by_user_id", sa.Uuid(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("prediction_type IN ('CLASSIFICATION', 'SENTIMENT')", name="ck_ai_prediction_type"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["reviewed_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["ticket_id"], ["tickets.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_ai_predictions_organization_id"), "ai_predictions", ["organization_id"], unique=False)
    op.create_index(op.f("ix_ai_predictions_ticket_id"), "ai_predictions", ["ticket_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_ai_predictions_ticket_id"), table_name="ai_predictions")
    op.drop_index(op.f("ix_ai_predictions_organization_id"), table_name="ai_predictions")
    op.drop_table("ai_predictions")
