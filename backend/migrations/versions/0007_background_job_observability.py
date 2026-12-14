"""Add background job retry references and indexing integrity guards.

Revision ID: 0007_bg_job_obs
Revises: 0006_smart_ticket_routing
Create Date: 2026-12-14
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0007_bg_job_obs"
down_revision: Union[str, Sequence[str], None] = "0006_smart_ticket_routing"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("background_jobs", sa.Column("document_version", sa.Integer(), nullable=True))
    op.add_column("background_jobs", sa.Column("storage_provider", sa.String(length=40), nullable=True))
    op.add_column("background_jobs", sa.Column("storage_bucket", sa.String(length=120), nullable=True))
    op.add_column("background_jobs", sa.Column("storage_path", sa.String(length=500), nullable=True))
    op.add_column("background_jobs", sa.Column("source_path", sa.String(length=500), nullable=True))
    op.add_column("background_jobs", sa.Column("source_checksum", sa.String(length=64), nullable=True))
    op.add_column("background_jobs", sa.Column("error_code", sa.String(length=60), nullable=True))
    op.add_column("background_jobs", sa.Column("retry_of_job_id", sa.Uuid(), nullable=True))
    op.add_column("background_jobs", sa.Column("claim_token", sa.Uuid(), nullable=True))
    op.add_column(
        "background_jobs",
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_check_constraint(
        "ck_background_job_retry_count_nonnegative", "background_jobs", "retry_count >= 0"
    )
    op.create_foreign_key(
        "fk_background_jobs_retry_of_job_id_background_jobs",
        "background_jobs",
        "background_jobs",
        ["retry_of_job_id"],
        ["id"],
        ondelete="RESTRICT",
    )
    op.create_index(
        "ix_background_jobs_retry_of_job_id", "background_jobs", ["retry_of_job_id"], unique=False
    )
    op.create_index(
        "uq_background_jobs_active_document_version",
        "background_jobs",
        ["organization_id", "resource_id", "document_version"],
        unique=True,
        postgresql_where=sa.text(
            "document_version IS NOT NULL AND job_type IN ('KNOWLEDGE_INDEX', 'KNOWLEDGE_REINDEX') "
            "AND status IN ('PENDING', 'RUNNING')"
        ),
    )
    op.create_unique_constraint(
        "uq_knowledge_chunks_doc_version_index",
        "knowledge_chunks",
        ["document_id", "document_version", "chunk_index"],
    )


def downgrade() -> None:
    op.drop_constraint("uq_knowledge_chunks_doc_version_index", "knowledge_chunks", type_="unique")
    op.drop_index("uq_background_jobs_active_document_version", table_name="background_jobs")
    op.drop_index("ix_background_jobs_retry_of_job_id", table_name="background_jobs")
    op.drop_constraint(
        "fk_background_jobs_retry_of_job_id_background_jobs", "background_jobs", type_="foreignkey"
    )
    op.drop_constraint("ck_background_job_retry_count_nonnegative", "background_jobs", type_="check")
    op.drop_column("background_jobs", "updated_at")
    op.drop_column("background_jobs", "claim_token")
    op.drop_column("background_jobs", "retry_of_job_id")
    op.drop_column("background_jobs", "error_code")
    op.drop_column("background_jobs", "source_checksum")
    op.drop_column("background_jobs", "storage_path")
    op.drop_column("background_jobs", "source_path")
    op.drop_column("background_jobs", "storage_bucket")
    op.drop_column("background_jobs", "storage_provider")
    op.drop_column("background_jobs", "document_version")
