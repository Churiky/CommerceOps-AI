from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

from sqlalchemy.orm import Session

from app.models.customer import Customer
from app.models.membership import Membership
from app.models.ticket import Ticket
from app.services.sla_service import build_ticket_sla_item


def _register_and_login(client, email: str, full_name: str) -> tuple[str, str]:
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password123!", "full_name": full_name},
    )
    assert reg.status_code == 201
    user_id = reg.json()["id"]
    login = client.post("/api/v1/auth/login", json={"email": email, "password": "Password123!"})
    assert login.status_code == 200
    return user_id, login.json()["access_token"]


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _default_targets():
    return {
        "URGENT": {"first_response_minutes": 15, "resolution_minutes": 240},
        "HIGH": {"first_response_minutes": 60, "resolution_minutes": 720},
        "MEDIUM": {"first_response_minutes": 240, "resolution_minutes": 1440},
        "LOW": {"first_response_minutes": 480, "resolution_minutes": 2880},
    }


def test_sla_status_calculation_rules():
    base = datetime(2026, 12, 12, 8, 0, 0, tzinfo=timezone.utc)
    # 1. NOT_APPLICABLE when no deadlines
    t_na = Ticket(
        id=uuid4(),
        organization_id=UUID("00000000-0000-0000-0000-000000000001"),
        customer_id=UUID("00000000-0000-0000-0000-000000000002"),
        subject="No SLA",
        description="Desc",
        priority="MEDIUM",
        status="OPEN",
        created_by_user_id=UUID("00000000-0000-0000-0000-000000000003"),
        created_at=base,
    )
    res_na = build_ticket_sla_item(t_na, now=base + timedelta(minutes=10))
    assert res_na.first_response_status == "NOT_APPLICABLE"
    assert res_na.resolution_status == "NOT_APPLICABLE"
    assert res_na.overall_status == "NOT_APPLICABLE"

    # 2. ON_TRACK vs AT_RISK (<= 20% remaining) vs BREACHED
    t = Ticket(
        id=uuid4(),
        organization_id=UUID("00000000-0000-0000-0000-000000000001"),
        customer_id=UUID("00000000-0000-0000-0000-000000000002"),
        subject="SLA Track",
        description="Desc",
        priority="HIGH",
        status="OPEN",
        created_by_user_id=UUID("00000000-0000-0000-0000-000000000003"),
        created_at=base,
        first_response_target_minutes=100,
        resolution_target_minutes=1000,
        first_response_due_at=base + timedelta(minutes=100),
        resolution_due_at=base + timedelta(minutes=1000),
    )
    # At +50m: 50m left on 100m target (50%) -> ON_TRACK
    r1 = build_ticket_sla_item(t, now=base + timedelta(minutes=50))
    assert r1.first_response_status == "ON_TRACK"
    assert r1.first_response_remaining_seconds == 3000

    # At +80m: 20m left on 100m target (exact 20%) -> AT_RISK
    r2 = build_ticket_sla_item(t, now=base + timedelta(minutes=80))
    assert r2.first_response_status == "AT_RISK"
    assert r2.overall_status == "AT_RISK"

    # At +105m: overdue -> BREACHED
    r3 = build_ticket_sla_item(t, now=base + timedelta(minutes=105))
    assert r3.first_response_status == "BREACHED"
    assert r3.first_response_remaining_seconds == -300
    assert r3.overall_status == "BREACHED"

    # Completed late -> stays BREACHED even after reply!
    t.first_response_at = base + timedelta(minutes=110)
    r4 = build_ticket_sla_item(t, now=base + timedelta(minutes=120))
    assert r4.first_response_status == "BREACHED"
    assert r4.first_response_remaining_seconds is None

    # Completed on time -> COMPLETED
    t.first_response_at = base + timedelta(minutes=40)
    t.resolved_at = base + timedelta(minutes=500)
    r5 = build_ticket_sla_item(t, now=base + timedelta(minutes=600))
    assert r5.first_response_status == "COMPLETED"
    assert r5.resolution_status == "COMPLETED"
    assert r5.overall_status == "COMPLETED"


def test_sla_lifecycle_config_rbac_and_isolation(client, db_session: Session):
    owner_id, owner_token = _register_and_login(client, "owner-sla@example.com", "Owner SLA")
    manager_id, manager_token = _register_and_login(client, "mgr-sla@example.com", "Manager SLA")
    agent_id, agent_token = _register_and_login(client, "agent-sla@example.com", "Agent SLA")
    _, outsider_token = _register_and_login(client, "out-sla@example.com", "Outsider SLA")

    ws = client.post(
        "/api/v1/workspaces",
        json={"name": "SLA Store", "slug": "sla-store", "business_type": "ecommerce"},
        headers=_headers(owner_token),
    ).json()
    ws_id = ws["id"]

    db_session.add_all(
        [
            Membership(organization_id=UUID(ws_id), user_id=UUID(manager_id), role="MANAGER"),
            Membership(organization_id=UUID(ws_id), user_id=UUID(agent_id), role="AGENT"),
        ]
    )
    cust = Customer(organization_id=UUID(ws_id), full_name="Khach SLA", email="ksla@example.com")
    db_session.add(cust)
    db_session.commit()
    db_session.refresh(cust)

    # Validation: reject invalid target <= 0
    bad_targets = _default_targets()
    bad_targets["URGENT"]["first_response_minutes"] = 0
    bad_res = client.put(
        f"/api/v1/workspaces/{ws_id}/sla/config",
        json={"enabled": True, "targets": bad_targets},
        headers=_headers(owner_token),
    )
    assert bad_res.status_code == 422

    # RBAC: MANAGER cannot PUT config (403), AGENT cannot GET config/overview (403)
    assert (
        client.put(
            f"/api/v1/workspaces/{ws_id}/sla/config",
            json={"enabled": True, "targets": _default_targets()},
            headers=_headers(manager_token),
        ).status_code
        == 403
    )
    assert (
        client.get(f"/api/v1/workspaces/{ws_id}/sla/config", headers=_headers(manager_token)).status_code == 200
    )
    assert (
        client.get(f"/api/v1/workspaces/{ws_id}/sla/config", headers=_headers(agent_token)).status_code == 403
    )
    assert (
        client.get(f"/api/v1/workspaces/{ws_id}/sla/overview", headers=_headers(agent_token)).status_code == 403
    )

    # OWNER enables SLA
    cfg_res = client.put(
        f"/api/v1/workspaces/{ws_id}/sla/config",
        json={"enabled": True, "targets": _default_targets(), "initialize_active_backlog": True},
        headers=_headers(owner_token),
    )
    assert cfg_res.status_code == 200
    assert cfg_res.json()["enabled"] is True

    # Create 2 tickets: T1 assigned to agent_id (MEDIUM), T2 unassigned (HIGH)
    t1 = client.post(
        f"/api/v1/workspaces/{ws_id}/tickets",
        json={
            "customer_id": str(cust.id),
            "assigned_user_id": agent_id,
            "subject": "Ticket 1",
            "description": "Body 1",
            "priority": "MEDIUM",
        },
        headers=_headers(owner_token),
    ).json()
    t2 = client.post(
        f"/api/v1/workspaces/{ws_id}/tickets",
        json={
            "customer_id": str(cust.id),
            "subject": "Ticket 2",
            "description": "Body 2",
            "priority": "HIGH",
        },
        headers=_headers(owner_token),
    ).json()

    # Check T1 SLA snapshot (MEDIUM: 240 / 1440)
    sla_t1 = client.get(f"/api/v1/workspaces/{ws_id}/sla/tickets/{t1['id']}", headers=_headers(agent_token))
    assert sla_t1.status_code == 200
    assert sla_t1.json()["first_response_target_minutes"] == 240
    assert sla_t1.json()["first_response_status"] == "ON_TRACK"

    # AGENT cannot view T2 SLA (not assigned to agent)
    assert (
        client.get(f"/api/v1/workspaces/{ws_id}/sla/tickets/{t2['id']}", headers=_headers(agent_token)).status_code
        == 403
    )
    agent_list = client.get(f"/api/v1/workspaces/{ws_id}/sla/tickets", headers=_headers(agent_token)).json()
    assert agent_list["total"] == 1
    assert agent_list["items"][0]["ticket_id"] == t1["id"]

    # Change T1 priority to URGENT -> snapshot updates to 15 / 240 + SLA_UPDATED event
    upd = client.patch(
        f"/api/v1/workspaces/{ws_id}/tickets/{t1['id']}",
        json={"priority": "URGENT"},
        headers=_headers(owner_token),
    )
    assert upd.status_code == 200
    assert any(e["event_type"] == "SLA_UPDATED" for e in upd.json()["events"])
    sla_t1_after_prio = client.get(
        f"/api/v1/workspaces/{ws_id}/sla/tickets/{t1['id']}", headers=_headers(owner_token)
    ).json()
    assert sla_t1_after_prio["first_response_target_minutes"] == 15

    # Internal note MUST NOT set first_response_at
    note_res = client.post(
        f"/api/v1/workspaces/{ws_id}/tickets/{t1['id']}/messages",
        json={"sender_type": "AGENT", "content": "Internal check", "is_internal": True},
        headers=_headers(agent_token),
    )
    assert note_res.status_code == 201
    sla_after_note = client.get(
        f"/api/v1/workspaces/{ws_id}/sla/tickets/{t1['id']}", headers=_headers(owner_token)
    ).json()
    assert sla_after_note["first_response_at"] is None

    # Public AGENT reply sets first_response_at once
    pub_res = client.post(
        f"/api/v1/workspaces/{ws_id}/tickets/{t1['id']}/messages",
        json={"sender_type": "AGENT", "content": "Chao ban, shop dang xu ly", "is_internal": False},
        headers=_headers(agent_token),
    )
    assert pub_res.status_code == 201
    first_ts = client.get(
        f"/api/v1/workspaces/{ws_id}/sla/tickets/{t1['id']}", headers=_headers(owner_token)
    ).json()["first_response_at"]
    assert first_ts is not None

    # Second public reply MUST NOT overwrite first_response_at
    client.post(
        f"/api/v1/workspaces/{ws_id}/tickets/{t1['id']}/messages",
        json={"sender_type": "AGENT", "content": "Follow-up", "is_internal": False},
        headers=_headers(agent_token),
    )
    assert (
        client.get(
            f"/api/v1/workspaces/{ws_id}/sla/tickets/{t1['id']}", headers=_headers(owner_token)
        ).json()["first_response_at"]
        == first_ts
    )

    # Change config afterwards -> T1 snapshot MUST NOT change
    new_targets = _default_targets()
    new_targets["URGENT"]["first_response_minutes"] = 5
    client.put(
        f"/api/v1/workspaces/{ws_id}/sla/config",
        json={"enabled": True, "targets": new_targets},
        headers=_headers(owner_token),
    )
    assert (
        client.get(
            f"/api/v1/workspaces/{ws_id}/sla/tickets/{t1['id']}", headers=_headers(owner_token)
        ).json()["first_response_target_minutes"]
        == 15
    )

    # Resolve T1 -> reopen -> resolve again: resolved_at preserved
    r1 = client.patch(
        f"/api/v1/workspaces/{ws_id}/tickets/{t1['id']}",
        json={"status": "RESOLVED"},
        headers=_headers(agent_token),
    ).json()
    first_resolved_at = r1["resolved_at"]
    assert first_resolved_at is not None
    client.patch(
        f"/api/v1/workspaces/{ws_id}/tickets/{t1['id']}",
        json={"status": "OPEN"},
        headers=_headers(agent_token),
    )
    r2 = client.patch(
        f"/api/v1/workspaces/{ws_id}/tickets/{t1['id']}",
        json={"status": "RESOLVED"},
        headers=_headers(agent_token),
    ).json()
    assert r2["resolved_at"] == first_resolved_at

    # Overview compliance rate: T1 completed on time -> 100%
    ov = client.get(f"/api/v1/workspaces/{ws_id}/sla/overview", headers=_headers(owner_token)).json()
    assert ov["total_tracked_tickets"] == 2
    assert ov["first_response_completed_count"] == 1
    assert ov["first_response_compliance_rate"] == 100.0
    assert ov["resolution_completed_count"] == 1
    assert ov["resolution_compliance_rate"] == 100.0

    # Cross-tenant isolation
    assert (
        client.get(f"/api/v1/workspaces/{ws_id}/sla/overview", headers=_headers(outsider_token)).status_code == 403
    )
