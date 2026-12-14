from uuid import UUID

from app.models.membership import Membership


def _setup_workspace_with_roles(client, db_session):
    def _reg_login(email, name):
        reg = client.post(
            "/api/v1/auth/register",
            json={"email": email, "password": "Password123", "full_name": name},
        )
        uid = reg.json()["id"]
        tok = client.post("/api/v1/auth/login", json={"email": email, "password": "Password123"}).json()[
            "access_token"
        ]
        return uid, {"Authorization": f"Bearer {tok}"}

    owner_id, h_owner = _reg_login("owner@techgear.vn", "Owner")
    mgr_id, h_mgr = _reg_login("manager@techgear.vn", "Manager")
    agent_id, h_agent = _reg_login("agent@techgear.vn", "Agent")
    other_id, h_other = _reg_login("other@aura.vn", "Other")

    ws_a = client.post(
        "/api/v1/workspaces",
        json={"name": "TechGear VN", "slug": "techgear-vn", "business_type": "Electronics"},
        headers=h_owner,
    ).json()["id"]
    ws_b = client.post(
        "/api/v1/workspaces",
        json={"name": "Aura Fashion", "slug": "aura-fashion", "business_type": "Fashion"},
        headers=h_other,
    ).json()["id"]

    db_session.add(Membership(organization_id=UUID(ws_a), user_id=UUID(mgr_id), role="MANAGER"))
    db_session.add(Membership(organization_id=UUID(ws_a), user_id=UUID(agent_id), role="AGENT"))
    db_session.commit()

    return ws_a, ws_b, owner_id, mgr_id, agent_id, other_id, h_owner, h_mgr, h_agent, h_other


def test_order_creation_cross_tenant_and_rollback(client, db_session):
    ws_a, ws_b, _, _, _, _, h_owner, _, _, h_other = _setup_workspace_with_roles(client, db_session)

    cust_a = client.post(
        f"/api/v1/workspaces/{ws_a}/customers",
        json={"full_name": "Khach A", "email": "khacha@example.com"},
        headers=h_owner,
    ).json()["id"]
    cust_b = client.post(
        f"/api/v1/workspaces/{ws_b}/customers",
        json={"full_name": "Khach B", "email": "khachb@example.com"},
        headers=h_other,
    ).json()["id"]

    prod_a = client.post(
        f"/api/v1/workspaces/{ws_a}/products",
        json={"sku": "SKU-A1", "name": "Headphone", "price": "500000.00"},
        headers=h_owner,
    ).json()["id"]
    prod_b = client.post(
        f"/api/v1/workspaces/{ws_b}/products",
        json={"sku": "SKU-B1", "name": "Dress", "price": "400000.00"},
        headers=h_other,
    ).json()["id"]

    # Valid order + items
    order_res = client.post(
        f"/api/v1/workspaces/{ws_a}/orders",
        json={
            "customer_id": cust_a,
            "order_number": "ORD-1001",
            "status": "CONFIRMED",
            "items": [{"product_id": prod_a, "quantity": 2}],
        },
        headers=h_owner,
    )
    assert order_res.status_code == 201
    order = order_res.json()
    assert order["total_amount"] == "1000000.00"
    assert len(order["items"]) == 1
    assert order["items"][0]["product_name"] == "Headphone"

    # Cross-tenant customer rejected
    bad_cust = client.post(
        f"/api/v1/workspaces/{ws_a}/orders",
        json={
            "customer_id": cust_b,
            "order_number": "ORD-1002",
            "items": [{"product_id": prod_a, "quantity": 1}],
        },
        headers=h_owner,
    )
    assert bad_cust.status_code == 404

    # Cross-tenant product rejected (no orphan order created)
    bad_prod = client.post(
        f"/api/v1/workspaces/{ws_a}/orders",
        json={
            "customer_id": cust_a,
            "order_number": "ORD-1003",
            "items": [{"product_id": prod_b, "quantity": 1}],
        },
        headers=h_owner,
    )
    assert bad_prod.status_code == 400
    orders_list = client.get(f"/api/v1/workspaces/{ws_a}/orders", headers=h_owner).json()
    assert orders_list["total"] == 1


def test_ticket_workflow_manager_and_agent_rbac(client, db_session):
    ws_a, ws_b, _, mgr_id, agent_id, other_id, h_owner, h_mgr, h_agent, h_other = (
        _setup_workspace_with_roles(client, db_session)
    )

    cust_a = client.post(
        f"/api/v1/workspaces/{ws_a}/customers",
        json={"full_name": "Khach Ticket", "email": "ticket@example.com"},
        headers=h_mgr,
    ).json()["id"]

    # MANAGER can view customers/orders, create & assign tickets, CANNOT patch workspace settings
    assert client.get(f"/api/v1/workspaces/{ws_a}/customers", headers=h_mgr).status_code == 200
    assert client.get(f"/api/v1/workspaces/{ws_a}/orders", headers=h_mgr).status_code == 200
    assert (
        client.patch(f"/api/v1/workspaces/{ws_a}", json={"name": "Nope"}, headers=h_mgr).status_code
        == 403
    )
    assert client.get(f"/api/v1/workspaces/{ws_b}/customers", headers=h_mgr).status_code == 403

    # AGENT cannot create products/customers/orders
    assert (
        client.post(
            f"/api/v1/workspaces/{ws_a}/products",
            json={"name": "Blocked", "price": "10.00"},
            headers=h_agent,
        ).status_code
        == 403
    )

    # Create ticket
    t_res = client.post(
        f"/api/v1/workspaces/{ws_a}/tickets",
        json={
            "customer_id": cust_a,
            "subject": "Don hang giao cham",
            "description": "Da dat 4 ngay chua nhan duoc.",
            "priority": "HIGH",
        },
        headers=h_agent,
    )
    assert t_res.status_code == 201
    ticket_id = t_res.json()["id"]
    assert any(e["event_type"] == "TICKET_CREATED" for e in t_res.json()["events"])

    # AGENT cannot edit unassigned ticket, cannot assign ticket
    assert (
        client.patch(
            f"/api/v1/workspaces/{ws_a}/tickets/{ticket_id}",
            json={"status": "IN_PROGRESS"},
            headers=h_agent,
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/v1/workspaces/{ws_a}/tickets/{ticket_id}/assign",
            json={"assigned_user_id": agent_id},
            headers=h_agent,
        ).status_code
        == 403
    )

    # MANAGER cannot assign ticket to user outside workspace
    assert (
        client.post(
            f"/api/v1/workspaces/{ws_a}/tickets/{ticket_id}/assign",
            json={"assigned_user_id": other_id},
            headers=h_mgr,
        ).status_code
        == 400
    )

    # MANAGER assigns ticket to AGENT -> AGENT can now update status to RESOLVED
    assign_res = client.post(
        f"/api/v1/workspaces/{ws_a}/tickets/{ticket_id}/assign",
        json={"assigned_user_id": agent_id},
        headers=h_mgr,
    )
    assert assign_res.status_code == 200

    upd_res = client.patch(
        f"/api/v1/workspaces/{ws_a}/tickets/{ticket_id}",
        json={"status": "RESOLVED"},
        headers=h_agent,
    )
    assert upd_res.status_code == 200
    assert upd_res.json()["resolved_at"] is not None

    # Public reply & internal note
    pub_msg = client.post(
        f"/api/v1/workspaces/{ws_a}/tickets/{ticket_id}/messages",
        json={"sender_type": "AGENT", "content": "Da kiem tra don hang.", "is_internal": False},
        headers=h_agent,
    )
    assert pub_msg.status_code == 201
    note_msg = client.post(
        f"/api/v1/workspaces/{ws_a}/tickets/{ticket_id}/messages",
        json={"sender_type": "AGENT", "content": "Internal: check courier.", "is_internal": True},
        headers=h_agent,
    )
    assert note_msg.status_code == 201

    # Dashboard summary reflects real DB counts
    summary = client.get(f"/api/v1/workspaces/{ws_a}/dashboard/summary", headers=h_owner)
    assert summary.status_code == 200
    assert summary.json()["customers_count"] == 1
    assert summary.json()["tickets_count"] == 1
    assert summary.json()["resolved_tickets_count"] == 1

    # Cross-tenant ticket access denied
    assert client.get(f"/api/v1/workspaces/{ws_a}/tickets/{ticket_id}", headers=h_other).status_code == 403
