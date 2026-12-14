"""SLA configuration and ticket SLA tracking columns

Revision ID: 0005_sla_monitoring
Revises: 0004_knowledge_base_rag
Create Date: 2026-12-12
"""

from datetime import datetime, timezone
import json
from typing import Sequence, Union
from uuid import uuid4

from alembic import op
import sqlalchemy as sa

revision: str = "0005_sla_monitoring"
down_revision: Union[str, Sequence[str], None] = "0004_knowledge_base_rag"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

DEFAULT_TARGETS = {
    "URGENT": {"first_response_minutes": 15, "resolution_minutes": 240},
    "HIGH": {"first_response_minutes": 60, "resolution_minutes": 720},
    "MEDIUM": {"first_response_minutes": 240, "resolution_minutes": 1440},
    "LOW": {"first_response_minutes": 480, "resolution_minutes": 2880},
}


def upgrade() -> None:
    op.create_table(
        "sla_configs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("targets_json", sa.JSON(), nullable=False),
        sa.Column("updated_by_user_id", sa.Uuid(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["updated_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("organization_id", name="uq_sla_configs_organization_id"),
    )
    op.create_index(op.f("ix_sla_configs_organization_id"), "sla_configs", ["organization_id"], unique=True)

    op.add_column("tickets", sa.Column("first_response_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("tickets", sa.Column("first_response_due_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("tickets", sa.Column("resolution_due_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("tickets", sa.Column("first_response_target_minutes", sa.Integer(), nullable=True))
    op.add_column("tickets", sa.Column("resolution_target_minutes", sa.Integer(), nullable=True))

    op.create_index(op.f("ix_tickets_first_response_at"), "tickets", ["first_response_at"], unique=False)
    op.create_index(op.f("ix_tickets_first_response_due_at"), "tickets", ["first_response_due_at"], unique=False)
    op.create_index(op.f("ix_tickets_resolution_due_at"), "tickets", ["resolution_due_at"], unique=False)

    # Backfill first_response_at from earliest non-internal AGENT message per ticket
    op.execute(
        """
        UPDATE tickets
        SET first_response_at = sub.first_reply_at
        FROM (
            SELECT ticket_id, MIN(created_at) AS first_reply_at
            FROM ticket_messages
            WHERE sender_type = 'AGENT' AND is_internal = false
            GROUP BY ticket_id
        ) AS sub
        WHERE tickets.id = sub.ticket_id
          AND tickets.first_response_at IS NULL;
        """
    )

    # Seed disabled default SLA configs for existing organizations
    conn = op.get_bind()
    org_ids = conn.execute(
        sa.text(
            "SELECT id FROM organizations WHERE id NOT IN (SELECT organization_id FROM sla_configs)"
        )
    ).scalars().all()
    now = datetime.now(timezone.utc)
    if org_ids:
        targets_str = json.dumps(DEFAULT_TARGETS)
        for oid in org_ids:
            conn.execute(
                sa.text(
                    """
                    INSERT INTO sla_configs (id, organization_id, enabled, targets_json, created_at, updated_at)
                    VALUES (:id, :org_id, false, CAST(:targets AS jsonb), :created_at, :updated_at)
                    """
                ),
                {
                    "id": str(uuid4()),
                    "org_id": str(oid),
                    "targets": targets_str,
                    "created_at": now,
                    "updated_at": now,
                },
            )


def downgrade() -> None:
    op.drop_index(op.f("ix_tickets_resolution_due_at"), table_name="tickets")
    op.drop_index(op.f("ix_tickets_first_response_due_at"), table_name="tickets")
    op.drop_index(op.f("ix_tickets_first_response_at"), table_name="tickets")

    op.drop_column("tickets", "resolution_target_minutes")
    op.drop_column("tickets", "first_response_target_minutes")
    op.drop_column("tickets", "resolution_due_at")
    op.drop_column("tickets", "first_response_due_at")
    op.drop_column("tickets", "first_response_at")

    op.drop_index(op.f("ix_sla_configs_organization_id"), table_name="sla_configs")
    op.drop_table("sla_configs")
