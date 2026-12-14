from uuid import UUID, uuid4

import pytest
from fastapi import BackgroundTasks
from sqlalchemy import select

from ai.rag.ingestion import compute_sha256
from app.models.background_job import BackgroundJob
from app.models.knowledge_document import KnowledgeDocument
from app.models.membership import Membership
from app.services import knowledge_service
from app.services.background_job_retry_service import ALLOWED_HANDLERS
from app.services.storage_provider import LocalDevStorageProvider


def _create_workspace(client, db_session, email: str, slug: str, role: str = "OWNER"):
    registered = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password123!", "full_name": "Retry API User"},
    )
    assert registered.status_code == 201
    token = client.post(
        "/api/v1/auth/login", json={"email": email, "password": "Password123!"}
    ).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    workspace = client.post(
        "/api/v1/workspaces",
        json={"name": slug, "slug": slug, "business_type": "Retail"},
        headers=headers,
    )
    assert workspace.status_code == 201
    workspace_id = UUID(workspace.json()["id"])
    if role != "OWNER":
        membership = db_session.scalar(
            select(Membership).where(
                Membership.organization_id == workspace_id,
                Membership.user_id == UUID(registered.json()["id"]),
            )
        )
        membership.role = role
        db_session.commit()
    return workspace_id, headers


def _failed_job(db_session, org_id, storage, *, source=b"retry source", checksum=None):
    stored = storage.put_object(org_id, f"source-{uuid4().hex}.txt", source, "text/plain")
    doc = KnowledgeDocument(
        organization_id=org_id,
        original_filename="policy.txt",
        display_name="Policy",
        file_type="txt",
        mime_type="text/plain",
        file_size=len(source),
        storage_provider=stored.provider,
        storage_bucket=stored.bucket,
        storage_path=stored.path,
        checksum=compute_sha256(source),
        version=1,
        status="FAILED",
    )
    db_session.add(doc)
    db_session.flush()
    job = BackgroundJob(
        organization_id=org_id,
        job_type="KNOWLEDGE_INDEX",
        resource_id=doc.id,
        document_version=1,
        storage_provider=stored.provider,
        storage_bucket=stored.bucket,
        storage_path=stored.path,
        source_checksum=checksum or doc.checksum,
        status="FAILED",
        retry_count=0,
        error_code="INTERNAL_ERROR",
        error_message="safe historical error",
    )
    db_session.add(job)
    db_session.commit()
    return doc, job


class _FakeEmbedder:
    model_id = "gemini-embedding-001"

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [[0.0] * 3072 for _ in texts]


@pytest.mark.parametrize("role", ["OWNER", "ADMIN"])
def test_retry_api_accepts_and_dispatches_original_handler(
    client, db_session, monkeypatch, tmp_path, role
):
    workspace_id, headers = _create_workspace(
        client, db_session, f"retry-{role.lower()}@example.com", f"retry-{role.lower()}", role
    )
    storage = LocalDevStorageProvider(str(tmp_path / role.lower()))
    doc, parent = _failed_job(db_session, workspace_id, storage)
    monkeypatch.setattr(knowledge_service, "get_storage_provider", lambda: storage)
    monkeypatch.setattr(knowledge_service, "get_embedding_client", lambda: _FakeEmbedder())
    monkeypatch.setattr(knowledge_service, "get_engine", lambda: db_session.get_bind())
    from app.services import background_job_retry_service

    monkeypatch.setattr(background_job_retry_service, "get_engine", lambda: db_session.get_bind())

    response = client.post(
        f"/api/v1/workspaces/{workspace_id}/jobs/{parent.id}/retry", headers=headers
    )

    assert response.status_code == 202
    payload = response.json()
    assert payload["parent_job_id"] == str(parent.id)
    assert payload["status"] == "PENDING"
    assert payload["retry_count"] == 1
    assert payload["document_version"] == 1
    assert payload["message"] == "Tác vụ retry đã được tiếp nhận và đang chờ thực thi."
    assert not {"storage_path", "storage_bucket", "source_checksum", "claim_token"} & payload.keys()
    db_session.expire_all()
    child = db_session.get(BackgroundJob, UUID(payload["child_job_id"]))
    assert child is not None
    assert child.retry_of_job_id == parent.id
    assert child.status == "COMPLETED"
    assert child.document_version == 1
    assert db_session.get(BackgroundJob, parent.id).status == "FAILED"
    assert db_session.get(KnowledgeDocument, doc.id).status == "INDEXED"


@pytest.mark.parametrize("role", ["MANAGER", "AGENT"])
def test_retry_api_denies_non_admin_roles(client, db_session, tmp_path, role):
    workspace_id, headers = _create_workspace(
        client, db_session, f"denied-{role.lower()}@example.com", f"denied-{role.lower()}", role
    )
    storage = LocalDevStorageProvider(str(tmp_path / role.lower()))
    _, parent = _failed_job(db_session, workspace_id, storage)

    response = client.post(
        f"/api/v1/workspaces/{workspace_id}/jobs/{parent.id}/retry", headers=headers
    )

    assert response.status_code == 403
    assert db_session.scalar(select(BackgroundJob.id).where(BackgroundJob.retry_of_job_id == parent.id)) is None


def test_retry_api_hides_cross_workspace_jobs_and_unknown_jobs(client, db_session):
    workspace_a, _ = _create_workspace(client, db_session, "retry-a@example.com", "retry-shop-a")
    workspace_b, headers_b = _create_workspace(client, db_session, "retry-b@example.com", "retry-shop-b")
    job = BackgroundJob(
        organization_id=workspace_a,
        job_type="KNOWLEDGE_INDEX",
        resource_id=uuid4(),
        status="FAILED",
    )
    db_session.add(job)
    db_session.commit()
    route = f"/api/v1/workspaces/{workspace_b}/jobs"

    assert client.post(f"{route}/{job.id}/retry", headers=headers_b).status_code == 404
    assert client.post(f"{route}/{uuid4()}/retry", headers=headers_b).status_code == 404


def test_retry_api_maps_invalid_source_and_state_without_child(client, db_session, tmp_path, monkeypatch):
    workspace_id, headers = _create_workspace(
        client, db_session, "retry-invalid@example.com", "retry-invalid"
    )
    storage = LocalDevStorageProvider(str(tmp_path / "source"))
    _, invalid_source = _failed_job(db_session, workspace_id, storage, checksum="0" * 64)
    valid_doc, valid_source = _failed_job(db_session, workspace_id, storage)
    storage.delete_object(valid_doc.storage_path)
    monkeypatch.setattr(knowledge_service, "get_storage_provider", lambda: storage)

    mismatch = client.post(
        f"/api/v1/workspaces/{workspace_id}/jobs/{invalid_source.id}/retry", headers=headers
    )
    missing = client.post(
        f"/api/v1/workspaces/{workspace_id}/jobs/{valid_source.id}/retry", headers=headers
    )
    completed = BackgroundJob(
        organization_id=workspace_id,
        job_type="KNOWLEDGE_INDEX",
        resource_id=uuid4(),
        status="COMPLETED",
    )
    db_session.add(completed)
    db_session.commit()
    invalid_state = client.post(
        f"/api/v1/workspaces/{workspace_id}/jobs/{completed.id}/retry", headers=headers
    )

    assert mismatch.status_code == 422
    assert missing.status_code == 422
    assert invalid_state.status_code == 409
    assert "storage_path" not in mismatch.text + missing.text
    assert db_session.scalar(
        select(BackgroundJob.id).where(BackgroundJob.retry_of_job_id.in_([invalid_source.id, valid_source.id]))
    ) is None


def test_retry_api_schedules_once_after_child_commit(client, db_session, monkeypatch, tmp_path):
    workspace_id, headers = _create_workspace(
        client, db_session, "retry-schedule@example.com", "retry-schedule"
    )
    storage = LocalDevStorageProvider(str(tmp_path / "source"))
    _, parent = _failed_job(db_session, workspace_id, storage)
    calls = []

    def scheduled_handler(child_id):
        calls.append(child_id)
        assert db_session.get(BackgroundJob, child_id) is not None

    monkeypatch.setitem(ALLOWED_HANDLERS, "KNOWLEDGE_INDEX", scheduled_handler)
    monkeypatch.setattr(knowledge_service, "get_storage_provider", lambda: storage)
    from app.services import background_job_retry_service

    monkeypatch.setattr(background_job_retry_service, "get_engine", lambda: db_session.get_bind())
    response = client.post(
        f"/api/v1/workspaces/{workspace_id}/jobs/{parent.id}/retry", headers=headers
    )

    assert response.status_code == 202
    child_id = UUID(response.json()["child_job_id"])
    assert calls == [child_id]
    assert db_session.get(BackgroundJob, child_id).status == "PENDING"
    duplicate = client.post(
        f"/api/v1/workspaces/{workspace_id}/jobs/{parent.id}/retry", headers=headers
    )
    assert duplicate.status_code == 409
    assert calls == [child_id]
    assert len(
        db_session.scalars(select(BackgroundJob).where(BackgroundJob.retry_of_job_id == parent.id)).all()
    ) == 1


def test_retry_api_scheduling_failure_keeps_safe_failed_child(
    client, db_session, monkeypatch, tmp_path
):
    workspace_id, headers = _create_workspace(
        client, db_session, "retry-schedule-fail@example.com", "retry-schedule-fail"
    )
    storage = LocalDevStorageProvider(str(tmp_path / "source"))
    doc, parent = _failed_job(db_session, workspace_id, storage)
    monkeypatch.setattr(knowledge_service, "get_storage_provider", lambda: storage)
    from app.services import background_job_retry_service

    monkeypatch.setattr(background_job_retry_service, "get_engine", lambda: db_session.get_bind())

    def fail_schedule(_self, *_args, **_kwargs):
        raise RuntimeError("private path should not escape")

    monkeypatch.setattr(BackgroundTasks, "add_task", fail_schedule)
    response = client.post(
        f"/api/v1/workspaces/{workspace_id}/jobs/{parent.id}/retry", headers=headers
    )

    assert response.status_code == 503
    assert "private path" not in response.text
    db_session.expire_all()
    child = db_session.scalar(
        select(BackgroundJob).where(BackgroundJob.retry_of_job_id == parent.id)
    )
    assert child is not None and child.status == "FAILED"
    assert child.error_code == "INTERNAL_ERROR"
    assert child.error_message == "Tác vụ không thể hoàn thành do lỗi hệ thống."
    assert db_session.get(BackgroundJob, parent.id).status == "FAILED"
    assert db_session.get(KnowledgeDocument, doc.id).last_error == child.error_message
