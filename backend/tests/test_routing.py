from uuid import UUID

from sqlalchemy.orm import Session

from app.models.ai_prediction import AiPrediction
from app.models.customer import Customer
from app.models.membership import Membership
from app.models.ticket import Ticket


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


def _default_weights():
    return {"URGENT": 4, "HIGH": 3, "MEDIUM": 2, "LOW": 1}


def test_routing_config_workload_selection_and_rbac(client, db_session: Session):
    owner_id, owner_token = _register_and_login(client, "owner-rt@example.com", "Owner RT")
    mgr_id, mgr_token = _register_and_login(client, "mgr-rt@example.com", "Manager RT")
    a1_id, a1_token = _register_and_login(client, "a1-rt@example.com", "Agent Alpha")
    a2_id, a2_token = _register_and_login(client, "a2-rt@example.com", "Agent Beta")
    outsider_id, outsider_token = _register_and_login(client, "out-rt@example.com", "Outsider RT")

    ws = client.post(
        "/api/v1/workspaces",
        json={"name": "Routing Store", "slug": "routing-store", "business_type": "ecommerce"},
        headers=_headers(owner_token),
    ).json()
    ws_id = ws["id"]

    db_session.add_all(
        [
            Membership(organization_id=UUID(ws_id), user_id=UUID(mgr_id), role="MANAGER"),
            Membership(organization_id=UUID(ws_id), user_id=UUID(a1_id), role="AGENT"),
            Membership(organization_id=UUID(ws_id), user_id=UUID(a2_id), role="AGENT"),
        ]
    )
    cust = Customer(organization_id=UUID(ws_id), full_name="Khach RT", email="krt@example.com")
    db_session.add(cust)
    db_session.commit()
    db_session.refresh(cust)

    # 1. Default routing config has auto_assign_enabled=False
    cfg0 = client.get(f"/api/v1/workspaces/{ws_id}/routing/config", headers=_headers(owner_token)).json()
    assert cfg0["auto_assign_enabled"] is False
    assert cfg0["max_active_workload"] == 20

    # 2. Validation & RBAC
    assert (
        client.put(
            f"/api/v1/workspaces/{ws_id}/routing/config",
            json={
                "auto_assign_enabled": True,
                "max_active_workload": 10,
                "priority_weights": _default_weights(),
                "category_specialist_map": {},
            },
            headers=_headers(mgr_token),
        ).status_code
        == 403
    )
    assert (
        client.get(f"/api/v1/workspaces/{ws_id}/routing/config", headers=_headers(a1_token)).status_code == 403
    )
    # Invalid specialist (outsider or manager not AGENT) rejected
    assert (
        client.put(
            f"/api/v1/workspaces/{ws_id}/routing/config",
            json={
                "auto_assign_enabled": False,
                "max_active_workload": 6,
                "priority_weights": _default_weights(),
                "category_specialist_map": {"SHIPPING": [outsider_id]},
            },
            headers=_headers(owner_token),
        ).status_code
        == 400
    )

    # 3. Configure max_active_workload=5, specialist for SHIPPING=[a1_id]
    cfg_upd = client.put(
        f"/api/v1/workspaces/{ws_id}/routing/config",
        json={
            "auto_assign_enabled": False,
            "max_active_workload": 5,
            "priority_weights": _default_weights(),
            "category_specialist_map": {"SHIPPING": [a1_id]},
        },
        headers=_headers(owner_token),
    )
    assert cfg_upd.status_code == 200

    # Seed tickets: a1 has 1 HIGH (weight 3) + 1 RESOLVED URGENT (excluded!); a2 has 0
    t_a1_active = Ticket(
        organization_id=UUID(ws_id),
        customer_id=cust.id,
        assigned_user_id=UUID(a1_id),
        subject="Active HIGH",
        description="Desc",
        priority="HIGH",
        status="OPEN",
        created_by_user_id=UUID(owner_id),
    )
    t_a1_resolved = Ticket(
        organization_id=UUID(ws_id),
        customer_id=cust.id,
        assigned_user_id=UUID(a1_id),
        subject="Resolved URGENT",
        description="Desc",
        priority="URGENT",
        status="RESOLVED",
        created_by_user_id=UUID(owner_id),
    )
    # Unassigned ticket without category, but has AI prediction SHIPPING
    t_unassigned = Ticket(
        organization_id=UUID(ws_id),
        customer_id=cust.id,
        subject="Don giao cham",
        description="Van chuyen cham",
        priority="MEDIUM",
        status="OPEN",
        created_by_user_id=UUID(owner_id),
    )
    db_session.add_all([t_a1_active, t_a1_resolved, t_unassigned])
    db_session.flush()
    db_session.add(
        AiPrediction(
            organization_id=UUID(ws_id),
            ticket_id=t_unassigned.id,
            model_name="tfidf-linearsvc",
            model_version="1.0.0-experimental-weak",
            prediction_type="CLASSIFICATION",
            predicted_label="SHIPPING",
            manual_reviewed=False,
        )
    )
    db_session.commit()

    # 4. Workload endpoint: Manager sees ALL, AGENT sees OWN
    wl_mgr = client.get(f"/api/v1/workspaces/{ws_id}/routing/workload", headers=_headers(mgr_token)).json()
    assert wl_mgr["scope"] == "ALL"
    by_id = {a["user_id"]: a for a in wl_mgr["agents"]}
    assert by_id[a1_id]["weighted_workload"] == 3
    assert by_id[a1_id]["assigned_active_tickets"] == 1
    assert by_id[a2_id]["weighted_workload"] == 0

    wl_agent = client.get(f"/api/v1/workspaces/{ws_id}/routing/workload", headers=_headers(a1_token)).json()
    assert wl_agent["scope"] == "OWN"
    assert len(wl_agent["agents"]) == 1
    assert wl_agent["agents"][0]["user_id"] == a1_id

    # 5. Suggest mode: recommends specialist a1_id (even though workload 3 > 0, specialist eligible!) and does NOT mutate
    sug = client.post(
        f"/api/v1/workspaces/{ws_id}/tickets/{t_unassigned.id}/routing/suggest",
        headers=_headers(mgr_token),
    )
    assert sug.status_code == 200
    sug_data = sug.json()
    assert sug_data["recommendation_status"] == "RECOMMENDED"
    assert sug_data["recommended_agent_id"] == a1_id
    assert sug_data["specialist_match"] is True
    assert sug_data["effective_category"] == "SHIPPING"
    assert sug_data["manual_approval_required"] is True

    # AGENT cannot suggest or assign
    assert (
        client.post(
            f"/api/v1/workspaces/{ws_id}/tickets/{t_unassigned.id}/routing/suggest",
            headers=_headers(a1_token),
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/v1/workspaces/{ws_id}/tickets/{t_unassigned.id}/routing/assign",
            json={"assigned_user_id": a1_id},
            headers=_headers(a1_token),
        ).status_code
        == 403
    )

    # 6. Apply Assignment by Manager -> updates ticket + creates ASSIGNED event
    asg = client.post(
        f"/api/v1/workspaces/{ws_id}/tickets/{t_unassigned.id}/routing/assign",
        json={"assigned_user_id": a1_id},
        headers=_headers(mgr_token),
    )
    assert asg.status_code == 200
    assert asg.json()["new_assignee_id"] == a1_id
    assert asg.json()["assignment_source"] == "MANUAL"
    assert any(
        e["event_type"] == "ASSIGNED" and (e.get("metadata_json") or {}).get("source") == "MANUAL"
        for e in asg.json()["ticket"]["events"]
    )

    # Duplicate/overwrite attempt without allow_overwrite -> 409 Conflict
    dup = client.post(
        f"/api/v1/workspaces/{ws_id}/tickets/{t_unassigned.id}/routing/assign",
        json={"assigned_user_id": a2_id},
        headers=_headers(mgr_token),
    )
    assert dup.status_code == 409

    # Suggest on already assigned ticket -> ALREADY_ASSIGNED
    sug_assigned = client.post(
        f"/api/v1/workspaces/{ws_id}/tickets/{t_unassigned.id}/routing/suggest",
        headers=_headers(mgr_token),
    ).json()
    assert sug_assigned["recommendation_status"] == "ALREADY_ASSIGNED"

    # Cross-tenant isolation
    assert (
        client.get(f"/api/v1/workspaces/{ws_id}/routing/workload", headers=_headers(outsider_token)).status_code
        == 403
    )


def test_auto_assign_on_ticket_creation_and_inbox_filters(client, db_session: Session):
    owner_id, owner_token = _register_and_login(client, "owner-aa@example.com", "Owner AA")
    a1_id, a1_token = _register_and_login(client, "a1-aa@example.com", "Agent One")

    ws = client.post(
        "/api/v1/workspaces",
        json={"name": "AutoAssign Store", "slug": "aa-store", "business_type": "fashion"},
        headers=_headers(owner_token),
    ).json()
    ws_id = ws["id"]

    db_session.add(Membership(organization_id=UUID(ws_id), user_id=UUID(a1_id), role="AGENT"))
    cust = Customer(organization_id=UUID(ws_id), full_name="Khach AA", email="kaa@example.com")
    db_session.add(cust)
    db_session.commit()
    db_session.refresh(cust)

    # Enable auto-assign with max_active_workload=4
    client.put(
        f"/api/v1/workspaces/{ws_id}/routing/config",
        json={
            "auto_assign_enabled": True,
            "max_active_workload": 4,
            "priority_weights": _default_weights(),
            "category_specialist_map": {},
        },
        headers=_headers(owner_token),
    )

    # Ticket 1 (URGENT = weight 4) -> auto-assigned to a1_id with AUTO event
    t1 = client.post(
        f"/api/v1/workspaces/{ws_id}/tickets",
        json={"customer_id": str(cust.id), "subject": "Auto 1", "description": "D1", "priority": "URGENT"},
        headers=_headers(owner_token),
    )
    assert t1.status_code == 201
    t1_data = t1.json()
    assert t1_data["assigned_user_id"] == a1_id
    assert any(
        e["event_type"] == "ASSIGNED" and (e.get("metadata_json") or {}).get("source") == "AUTO"
        for e in t1_data["events"]
    )

    # Now a1_id has workload 4/4 (ineligible). Ticket 2 stays unassigned!
    t2 = client.post(
        f"/api/v1/workspaces/{ws_id}/tickets",
        json={"customer_id": str(cust.id), "subject": "Auto 2", "description": "D2", "priority": "LOW"},
        headers=_headers(owner_token),
    )
    assert t2.status_code == 201
    assert t2.json()["assigned_user_id"] is None

    # Inbox filters: unassigned=true & assigned_to_me=true
    unassigned_res = client.get(
        f"/api/v1/workspaces/{ws_id}/tickets?unassigned=true", headers=_headers(owner_token)
    ).json()
    assert unassigned_res["total"] == 1
    assert unassigned_res["items"][0]["id"] == t2.json()["id"]

    mine_res = client.get(
        f"/api/v1/workspaces/{ws_id}/tickets?assigned_to_me=true", headers=_headers(a1_token)
    ).json()
    assert mine_res["total"] == 1
    assert mine_res["items"][0]["id"] == t1_data["id"]


def test_projected_workload_excludes_agent_when_incoming_exceeds_max(client, db_session: Session):
    owner_id, owner_token = _register_and_login(client, "owner-pw@example.com", "Owner PW")
    a1_id, _ = _register_and_login(client, "a1-pw@example.com", "Agent PW")

    ws = client.post(
        "/api/v1/workspaces",
        json={"name": "PW Store", "slug": "pw-store", "business_type": "electronics"},
        headers=_headers(owner_token),
    ).json()
    ws_id = ws["id"]

    db_session.add(Membership(organization_id=UUID(ws_id), user_id=UUID(a1_id), role="AGENT"))
    cust = Customer(organization_id=UUID(ws_id), full_name="Khach PW", email="kpw@example.com")
    db_session.add(cust)
    db_session.commit()
    db_session.refresh(cust)

    # Max workload = 20; seed agent with 19 (4 URGENT = 16 + 1 HIGH = 3 -> 19)
    for idx in range(4):
        db_session.add(
            Ticket(
                organization_id=UUID(ws_id),
                customer_id=cust.id,
                assigned_user_id=UUID(a1_id),
                subject=f"U{idx}",
                description="D",
                priority="URGENT",
                status="OPEN",
                created_by_user_id=UUID(owner_id),
            )
        )
    db_session.add(
        Ticket(
            organization_id=UUID(ws_id),
            customer_id=cust.id,
            assigned_user_id=UUID(a1_id),
            subject="H1",
            description="D",
            priority="HIGH",
            status="OPEN",
            created_by_user_id=UUID(owner_id),
        )
    )
    incoming_urgent = Ticket(
        organization_id=UUID(ws_id),
        customer_id=cust.id,
        subject="Incoming URGENT",
        description="Needs weight 4",
        priority="URGENT",
        status="OPEN",
        created_by_user_id=UUID(owner_id),
    )
    db_session.add(incoming_urgent)
    db_session.commit()
    db_session.refresh(incoming_urgent)

    # Current workload is 19 < 20, but 19 + 4 = 23 > 20 -> candidate MUST be excluded!
    sug = client.post(
        f"/api/v1/workspaces/{ws_id}/tickets/{incoming_urgent.id}/routing/suggest",
        headers=_headers(owner_token),
    )
    assert sug.status_code == 200
    data = sug.json()
    assert data["recommendation_status"] == "NO_ELIGIBLE_AGENTS"
    assert data["candidates"][0]["current_workload"] == 19
    assert data["candidates"][0]["eligible"] is False

    # Direct assign must also reject with 400
    asg = client.post(
        f"/api/v1/workspaces/{ws_id}/tickets/{incoming_urgent.id}/routing/assign",
        json={"assigned_user_id": a1_id},
        headers=_headers(owner_token),
    )
    assert asg.status_code == 400
