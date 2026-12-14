from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import BackgroundTasks, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from ai.rag.ingestion import compute_sha256
from app.models.background_job import BackgroundJob
from app.models.knowledge_chunk import KnowledgeChunk
from app.models.knowledge_document import KnowledgeDocument
from app.models.organization import Organization
from app.services import knowledge_service
from app.services.background_job_retry_service import retry_failed_background_job
from app.services.storage_provider import LocalDevStorageProvider


class _FakeEmbedder:
    model_id = "gemini-embedding-001"

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [[0.0] * 3072 for _ in texts]


def _add_workspace(db_session):
    org_id = uuid4()
    db_session.add(
        Organization(id=org_id, name="Retry Shop", slug=f"retry-{org_id.hex[:10]}", business_type="Retail")
    )
    db_session.commit()
    return org_id


def _add_document(db_session, org_id, storage, version, content, *, active=False, status="FAILED"):
    document_id = uuid4()
    stored = storage.put_object(org_id, f"document-v{version}.txt", content, "text/plain")
    doc = KnowledgeDocument(
        id=document_id,
        organization_id=org_id,
        original_filename="policy.txt",
        display_name="Policy",
        file_type="txt",
        mime_type="text/plain",
        file_size=len(content),
        storage_provider=stored.provider,
        storage_path=stored.path,
        checksum=compute_sha256(content),
        version=version,
        is_active_version=active,
        status=status,
    )
    db_session.add(doc)
    db_session.commit()
    return doc


def _job_for(doc, *, status="FAILED", retry_count=0, checksum=None):
    return BackgroundJob(
        id=uuid4(),
        organization_id=doc.organization_id,
        job_type="KNOWLEDGE_INDEX",
        resource_id=doc.id,
        document_version=doc.version,
        storage_provider=doc.storage_provider,
        storage_bucket=doc.storage_bucket,
        storage_path=doc.storage_path,
        source_path=doc.source_path,
        source_checksum=checksum or doc.checksum,
        status=status,
        retry_count=retry_count,
        error_code="INTERNAL_ERROR" if status == "FAILED" else None,
        error_message="A secret detail must remain private" if status == "FAILED" else None,
    )


def test_retry_reexecutes_exact_old_version_without_promoting_it(client, db_session, monkeypatch, tmp_path):
    org_id = _add_workspace(db_session)
    storage = LocalDevStorageProvider(str(tmp_path / "source"))
    content_v1 = b"Version one policy content."
    content_v2 = b"Version two policy content."
    doc_v1 = _add_document(db_session, org_id, storage, 1, content_v1, active=False)
    doc_v2 = _add_document(db_session, org_id, storage, 2, content_v2, active=True, status="INDEXED")
    db_session.add(
        KnowledgeChunk(
            organization_id=org_id,
            document_id=doc_v2.id,
            document_version=2,
            chunk_index=0,
            content="version two indexed chunk",
            content_hash="2" * 64,
            embedding=[0.0] * 3072,
            embedding_model="gemini-embedding-001",
            embedding_dimension=3072,
        )
    )
    parent = _job_for(doc_v1)
    db_session.add(parent)
    db_session.commit()

    monkeypatch.setattr(knowledge_service, "get_storage_provider", lambda: storage)
    monkeypatch.setattr(knowledge_service, "get_embedding_client", lambda: _FakeEmbedder())
    monkeypatch.setattr(knowledge_service, "get_engine", lambda: db_session.get_bind())
    tasks = BackgroundTasks()
    child_response = retry_failed_background_job(db_session, org_id, parent.id, tasks)
    child_id = child_response.child_job_id
    assert child_response.retry_count == 1
    db_session.rollback()

    task = tasks.tasks[0]
    task.func(*task.args, **task.kwargs)

    db_session.expire_all()
    parent_after = db_session.get(BackgroundJob, parent.id)
    child_after = db_session.get(BackgroundJob, child_id)
    old_after = db_session.get(KnowledgeDocument, doc_v1.id)
    new_after = db_session.get(KnowledgeDocument, doc_v2.id)
    assert parent_after.status == "FAILED"
    assert parent_after.error_message == "A secret detail must remain private"
    assert child_after.retry_of_job_id == parent.id
    assert child_after.retry_count == 1
    assert child_after.status == "COMPLETED"
    assert old_after.status == "INDEXED"
    assert old_after.is_active_version is False
    assert new_after.is_active_version is True
    old_chunks = db_session.scalars(
        select(KnowledgeChunk).where(KnowledgeChunk.document_id == doc_v1.id)
    ).all()
    new_chunks = db_session.scalars(
        select(KnowledgeChunk).where(KnowledgeChunk.document_id == doc_v2.id)
    ).all()
    assert len(old_chunks) == 1 and "Version one" in old_chunks[0].content
    assert len(new_chunks) == 1 and new_chunks[0].content == "version two indexed chunk"


def test_retry_chain_allows_three_attempts_and_rejects_fourth(client, db_session, monkeypatch, tmp_path):
    org_id = _add_workspace(db_session)
    storage = LocalDevStorageProvider(str(tmp_path / "source"))
    doc = _add_document(db_session, org_id, storage, 1, b"Retry chain source.")
    current = _job_for(doc)
    db_session.add(current)
    db_session.commit()
    monkeypatch.setattr(knowledge_service, "get_storage_provider", lambda: storage)

    for expected_count in range(1, 4):
        tasks = BackgroundTasks()
        child = retry_failed_background_job(db_session, org_id, current.id, tasks)
        assert child.retry_count == expected_count
        child_row = db_session.get(BackgroundJob, child.child_job_id)
        assert child_row.retry_of_job_id == current.id
        claimed = knowledge_service._claim_indexing_job(db_session, child.child_job_id)
        assert claimed is not None
        assert claimed[0].retry_count == expected_count
        child_row.status = "FAILED"
        db_session.get(KnowledgeDocument, child_row.resource_id).status = "FAILED"
        db_session.commit()
        current = db_session.get(BackgroundJob, child.child_job_id)

    with pytest.raises(HTTPException) as exc:
        retry_failed_background_job(db_session, org_id, current.id, BackgroundTasks())
    assert exc.value.status_code == 409
    assert db_session.scalar(select(BackgroundJob.retry_count).where(BackgroundJob.id == current.id)) == 3


def test_source_checksum_failure_creates_no_child(client, db_session, monkeypatch, tmp_path):
    org_id = _add_workspace(db_session)
    storage = LocalDevStorageProvider(str(tmp_path / "source"))
    doc = _add_document(db_session, org_id, storage, 1, b"immutable source")
    parent = _job_for(doc, checksum="0" * 64)
    db_session.add(parent)
    db_session.commit()
    monkeypatch.setattr(knowledge_service, "get_storage_provider", lambda: storage)

    with pytest.raises(HTTPException) as exc:
        retry_failed_background_job(db_session, org_id, parent.id, BackgroundTasks())
    assert exc.value.status_code == 422
    assert db_session.scalar(select(BackgroundJob.id).where(BackgroundJob.retry_of_job_id == parent.id)) is None


@pytest.mark.parametrize("job_status", ["PENDING", "RUNNING", "COMPLETED"])
def test_non_failed_job_cannot_be_retried(db_session, tmp_path, job_status):
    org_id = _add_workspace(db_session)
    storage = LocalDevStorageProvider(str(tmp_path / "source"))
    doc = _add_document(db_session, org_id, storage, 1, b"source")
    parent = _job_for(doc, status=job_status)
    db_session.add(parent)
    db_session.commit()

    with pytest.raises(HTTPException) as exc:
        retry_failed_background_job(db_session, org_id, parent.id, BackgroundTasks())
    assert exc.value.status_code == 409
    assert db_session.scalar(select(BackgroundJob.id).where(BackgroundJob.retry_of_job_id == parent.id)) is None


def test_unsupported_job_type_cannot_be_retried(db_session, tmp_path, monkeypatch):
    org_id = _add_workspace(db_session)
    storage = LocalDevStorageProvider(str(tmp_path / "source"))
    doc = _add_document(db_session, org_id, storage, 1, b"source")
    parent = _job_for(doc)
    parent.job_type = "UNSUPPORTED"
    db_session.add(parent)
    db_session.commit()

    with pytest.raises(HTTPException) as exc:
        retry_failed_background_job(db_session, org_id, parent.id, BackgroundTasks())
    assert exc.value.status_code == 409
    assert db_session.scalar(select(BackgroundJob.id).where(BackgroundJob.retry_of_job_id == parent.id)) is None


def test_missing_source_fails_job_without_replacing_existing_chunks(db_session, monkeypatch, tmp_path):
    org_id = _add_workspace(db_session)
    storage = LocalDevStorageProvider(str(tmp_path / "source"))
    doc = _add_document(db_session, org_id, storage, 1, b"source removed", status="INDEXED", active=True)
    job = _job_for(doc, status="PENDING")
    db_session.add(job)
    db_session.add(
        KnowledgeChunk(
            organization_id=org_id,
            document_id=doc.id,
            document_version=1,
            chunk_index=0,
            content="existing good chunk",
            content_hash="3" * 64,
            embedding=[0.0] * 3072,
            embedding_model="gemini-embedding-001",
            embedding_dimension=3072,
        )
    )
    db_session.commit()
    storage.delete_object(doc.storage_path)
    monkeypatch.setattr(knowledge_service, "get_storage_provider", lambda: storage)

    error_code = knowledge_service._execute_indexing_job(db_session, job.id)

    db_session.expire_all()
    failed = db_session.get(BackgroundJob, job.id)
    chunks = db_session.scalars(select(KnowledgeChunk).where(KnowledgeChunk.document_id == doc.id)).all()
    assert error_code == "SOURCE_MISSING"
    assert failed.status == "FAILED"
    assert failed.error_code == "SOURCE_MISSING"
    assert failed.error_message == "Không tìm thấy file nguồn để xử lý."
    assert len(chunks) == 1 and chunks[0].content == "existing good chunk"


def test_stale_claim_cannot_replace_chunks(db_session, monkeypatch, tmp_path):
    org_id = _add_workspace(db_session)
    storage = LocalDevStorageProvider(str(tmp_path / "source"))
    doc = _add_document(db_session, org_id, storage, 1, b"current source", status="INDEXED", active=True)
    job = _job_for(doc, status="PENDING")
    db_session.add(job)
    db_session.add(
        KnowledgeChunk(
            organization_id=org_id,
            document_id=doc.id,
            document_version=1,
            chunk_index=0,
            content="previous valid chunk",
            content_hash="4" * 64,
            embedding=[0.0] * 3072,
            embedding_model="gemini-embedding-001",
            embedding_dimension=3072,
        )
    )
    db_session.commit()

    claimed = knowledge_service._claim_indexing_job(db_session, job.id)
    assert claimed is not None
    _, claimed_doc, stale_token = claimed
    current_job = db_session.get(BackgroundJob, job.id)
    current_job.claim_token = uuid4()
    db_session.commit()

    with pytest.raises(knowledge_service.StaleClaimError):
        knowledge_service.index_document_bytes(
            db_session,
            claimed_doc,
            b"current source",
            embedding_client=_FakeEmbedder(),
            job_id=job.id,
            claim_token=stale_token,
        )
    db_session.rollback()

    chunks = db_session.scalars(select(KnowledgeChunk).where(KnowledgeChunk.document_id == doc.id)).all()
    assert len(chunks) == 1
    assert chunks[0].content == "previous valid chunk"


def test_chunk_insert_failure_rolls_back_replacement(db_session, tmp_path):
    org_id = _add_workspace(db_session)
    storage = LocalDevStorageProvider(str(tmp_path / "source"))
    doc = _add_document(db_session, org_id, storage, 1, b"current source", status="INDEXED", active=True)
    db_session.add(
        KnowledgeChunk(
            organization_id=org_id,
            document_id=doc.id,
            document_version=1,
            chunk_index=0,
            content="previous valid chunk",
            content_hash="5" * 64,
            embedding=[0.0] * 3072,
            embedding_model="gemini-embedding-001",
            embedding_dimension=3072,
        )
    )
    db_session.commit()
    chunk = SimpleNamespace(
        chunk_index=0,
        heading=None,
        content="replacement chunk",
        content_hash="6" * 64,
        page_number=None,
        source_filename="policy.txt",
        word_count=2,
    )

    with pytest.raises(IntegrityError):
        knowledge_service._persist_document_chunks(
            db_session,
            document_id=doc.id,
            organization_id=org_id,
            document_version=1,
            source_checksum=doc.checksum,
            display_name=doc.display_name,
            chunks=[chunk, chunk],
            vectors=[[0.0] * 3072, [0.0] * 3072],
            embedding_model="gemini-embedding-001",
        )
    db_session.rollback()
    chunks = db_session.scalars(select(KnowledgeChunk).where(KnowledgeChunk.document_id == doc.id)).all()
    assert len(chunks) == 1
    assert chunks[0].content == "previous valid chunk"


def test_legacy_document_error_is_sanitized_for_response(db_session, tmp_path):
    org_id = _add_workspace(db_session)
    storage = LocalDevStorageProvider(str(tmp_path / "source"))
    doc = _add_document(db_session, org_id, storage, 1, b"legacy source")
    doc.last_error = "provider response included a token and filesystem path"
    db_session.commit()

    response = knowledge_service._to_doc_response(db_session, doc)

    assert response.last_error == "Tác vụ không thể hoàn thành do lỗi hệ thống."


def test_deleted_document_is_not_revived_by_pending_job(db_session, monkeypatch, tmp_path):
    org_id = _add_workspace(db_session)
    storage = LocalDevStorageProvider(str(tmp_path / "source"))
    doc = _add_document(db_session, org_id, storage, 1, b"deleted source", status="DELETED")
    job = _job_for(doc, status="PENDING")
    db_session.add(job)
    db_session.commit()

    error_code = knowledge_service._execute_indexing_job(db_session, job.id)

    db_session.expire_all()
    assert error_code == "SOURCE_MISSING"
    assert db_session.get(KnowledgeDocument, doc.id).status == "DELETED"
    assert db_session.get(BackgroundJob, job.id).status == "FAILED"
