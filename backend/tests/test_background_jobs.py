from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

from sqlalchemy import select

from app.models.background_job import BackgroundJob
from app.models.knowledge_document import KnowledgeDocument
from app.models.membership import Membership


def _create_workspace(client, email: str, name: str, slug: str):
    registered = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password123!", "full_name": name},
    )
    assert registered.status_code == 201
    token = client.post(
        "/api/v1/auth/login", json={"email": email, "password": "Password123!"}
    ).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    workspace = client.post(
        "/api/v1/workspaces",
        json={"name": name, "slug": slug, "business_type": "Retail"},
        headers=headers,
    )
    assert workspace.status_code == 201
    return registered.json()["id"], workspace.json()["id"], headers


def test_job_management_filters_pagination_detail_and_legacy_sanitization(client, db_session):
    user_id_raw, workspace_id, headers = _create_workspace(
        client, "jobs_owner@example.com", "Jobs Owner", "jobs-owner"
    )
    user_id = UUID(user_id_raw)
    org_id = UUID(workspace_id)
    now = datetime.now(timezone.utc)
    doc_id = uuid4()
    db_session.add(
        KnowledgeDocument(
            id=doc_id,
            organization_id=org_id,
            original_filename="policy.md",
            display_name="Shipping policy",
            file_type="md",
            mime_type="text/markdown",
            file_size=100,
            storage_provider="local_dev",
            checksum="a" * 64,
            version=2,
        )
    )
    parent = BackgroundJob(
        id=uuid4(),
        organization_id=org_id,
        job_type="KNOWLEDGE_INDEX",
        resource_id=doc_id,
        document_version=1,
        source_checksum="b" * 64,
        status="FAILED",
        retry_count=0,
        error_code="UNKNOWN_PRIVATE_ERROR",
        error_message="DATABASE_URL=do-not-return-this",
        created_at=now - timedelta(hours=2),
        updated_at=now - timedelta(hours=1),
        started_at=now - timedelta(minutes=70),
        completed_at=now - timedelta(minutes=60),
    )
    child = BackgroundJob(
        id=uuid4(),
        organization_id=org_id,
        job_type="KNOWLEDGE_INDEX",
        resource_id=doc_id,
        document_version=1,
        source_checksum="b" * 64,
        retry_of_job_id=parent.id,
        status="PENDING",
        retry_count=1,
        error_message="raw historical provider detail",
        created_at=now - timedelta(minutes=20),
        updated_at=now - timedelta(minutes=20),
    )
    recent = BackgroundJob(
        id=uuid4(),
        organization_id=org_id,
        job_type="KNOWLEDGE_REINDEX",
        resource_id=doc_id,
        document_version=2,
        status="RUNNING",
        retry_count=0,
        created_at=now - timedelta(minutes=2),
        updated_at=now - timedelta(minutes=1),
        started_at=now - timedelta(minutes=1),
    )
    stale_running = BackgroundJob(
        id=uuid4(),
        organization_id=org_id,
        job_type="KNOWLEDGE_REINDEX",
        resource_id=doc_id,
        document_version=3,
        status="RUNNING",
        retry_count=0,
        created_at=now - timedelta(minutes=50),
        updated_at=now - timedelta(minutes=40),
        started_at=now - timedelta(minutes=50),
    )
    db_session.add_all([parent, child, recent, stale_running])
    db_session.commit()

    base = f"/api/v1/workspaces/{workspace_id}/jobs"
    listed = client.get(f"{base}?page=1&page_size=1&sort_by=created_at&sort_order=asc", headers=headers)
    assert listed.status_code == 200
    assert listed.json()["total"] == 4
    assert listed.json()["total_pages"] == 4
    assert listed.json()["items"][0]["id"] == str(parent.id)

    filtered = client.get(f"{base}?status=PENDING&job_type=KNOWLEDGE_INDEX", headers=headers)
    assert filtered.status_code == 200
    assert filtered.json()["total"] == 1
    assert filtered.json()["items"][0]["document_display_name"] == "Shipping policy"
    assert filtered.json()["items"][0]["stale_suspected"] is True
    assert filtered.json()["items"][0]["resource_id"] == str(doc_id)
    resource_filter = client.get(f"{base}?resource_id={doc_id}", headers=headers).json()
    assert resource_filter["total"] == 4
    date_start = (now - timedelta(minutes=30)).isoformat().replace("+00:00", "Z")
    date_filter_response = client.get(f"{base}?start_date={date_start}", headers=headers)
    assert date_filter_response.status_code == 200
    date_filter = date_filter_response.json()
    assert date_filter["total"] == 2

    out_of_range = client.get(f"{base}?page=50", headers=headers).json()
    assert out_of_range["items"] == []
    assert out_of_range["total"] == 4
    running = client.get(f"{base}?status=RUNNING&sort_by=created_at&sort_order=asc", headers=headers).json()
    assert [item["stale_suspected"] for item in running["items"]] == [True, False]
    assert running["items"][0]["duration_seconds"] >= 3000

    detail = client.get(f"{base}/{child.id}", headers=headers)
    assert detail.status_code == 200
    assert detail.json()["document_version"] == 1
    assert detail.json()["retry_parent_status"] == "FAILED"
    assert detail.json()["duration_seconds"] is None
    assert detail.json()["public_error_message"] == "Tác vụ không thể hoàn thành do lỗi hệ thống."
    assert "raw historical" not in detail.text
    assert "storage_path" not in detail.json()
    parent_detail = client.get(f"{base}/{parent.id}", headers=headers).json()
    assert parent_detail["retry_child_count"] == 1
    assert parent_detail["duration_seconds"] == 600

    legacy = client.get(
        f"/api/v1/workspaces/{workspace_id}/knowledge/jobs/{parent.id}", headers=headers
    )
    assert legacy.status_code == 200
    assert legacy.json()["error_message"] == "Tác vụ không thể hoàn thành do lỗi hệ thống."
    assert "DATABASE_URL" not in legacy.text

    invalid = client.get(f"{base}?sort_by=error_message", headers=headers)
    assert invalid.status_code == 422
    invalid_dates = client.get(
        f"{base}?start_date=2026-12-15T00:00:00Z&end_date=2026-12-14T00:00:00Z",
        headers=headers,
    )
    assert invalid_dates.status_code == 422

    membership = db_session.scalar(
        select(Membership).where(Membership.organization_id == org_id, Membership.user_id == user_id)
    )
    for role, expected in (("ADMIN", 200), ("MANAGER", 200), ("AGENT", 403)):
        membership.role = role
        db_session.commit()
        assert client.get(base, headers=headers).status_code == expected


def test_job_management_is_tenant_scoped(client, db_session):
    _, workspace_a, headers_a = _create_workspace(client, "jobs_a@example.com", "Shop A", "jobs-shop-a")
    _, workspace_b, headers_b = _create_workspace(client, "jobs_b@example.com", "Shop B", "jobs-shop-b")
    org_a = UUID(workspace_a)
    job = BackgroundJob(
        id=uuid4(),
        organization_id=org_a,
        job_type="KNOWLEDGE_INDEX",
        resource_id=uuid4(),
        status="FAILED",
    )
    db_session.add(job)
    db_session.commit()

    route = f"/api/v1/workspaces/{workspace_b}/jobs/{job.id}"
    assert client.get(route, headers=headers_b).status_code == 404
    assert client.get(f"/api/v1/workspaces/{workspace_b}/jobs", headers=headers_b).json()["total"] == 0
