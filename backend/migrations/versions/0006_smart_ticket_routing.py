"""Smart ticket routing configuration table

Revision ID: 0006_smart_ticket_routing
Revises: 0005_sla_monitoring
Create Date: 2026-12-12
"""

from datetime import datetime, timezone
import json
from typing import Sequence, Union
from uuid import uuid4

from alembic import op
import sqlalchemy as sa

revision: str = "0006_smart_ticket_routing"
down_revision: Union[str, Sequence[str], None] = "0005_sla_monitoring"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

DEFAULT_WEIGHTS = {"URGENT": 4, "HIGH": 3, "MEDIUM": 2, "LOW": 1}


def upgrade() -> None:
    op.create_table(
        "routing_configs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("auto_assign_enabled", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("max_active_workload", sa.Integer(), nullable=False, server_default="20"),
        sa.Column("priority_weights", sa.JSON(), nullable=False),
        sa.Column("category_specialist_map", sa.JSON(), nullable=False),
        sa.Column("updated_by_user_id", sa.Uuid(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("max_active_workload >= 1", name="ck_routing_max_workload_positive"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["updated_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("organization_id", name="uq_routing_configs_organization_id"),
    )
    op.create_index(op.f("ix_routing_configs_organization_id"), "routing_configs", ["organization_id"], unique=True)

    conn = op.get_bind()
    org_ids = conn.execute(
        sa.text("SELECT id FROM organizations WHERE id NOT IN (SELECT organization_id FROM routing_configs)")
    ).scalars().all()
    now = datetime.now(timezone.utc)
    if org_ids:
        weights_str = json.dumps(DEFAULT_WEIGHTS)
        for oid in org_ids:
            conn.execute(
                sa.text(
                    """
                    INSERT INTO routing_configs (
                        id, organization_id, auto_assign_enabled, max_active_workload,
                        priority_weights, category_specialist_map, created_at, updated_at
                    )
                    VALUES (
                        :id, :org_id, false, 20,
                        CAST(:weights AS jsonb), CAST(:specialists AS jsonb), :created_at, :updated_at
                    )
                    """
                ),
                {
                    "id": str(uuid4()),
                    "org_id": str(oid),
                    "weights": weights_str,
                    "specialists": "{}",
                    "created_at": now,
                    "updated_at": now,
                },
            )


def downgrade() -> None:
    op.drop_index(op.f("ix_routing_configs_organization_id"), table_name="routing_configs")
    op.drop_table("routing_configs")
