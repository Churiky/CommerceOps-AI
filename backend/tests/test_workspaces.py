from uuid import UUID

from app.models.membership import Membership


def _register_and_login(client, email: str, full_name: str) -> tuple[str, str]:
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password123", "full_name": full_name},
    )
    assert reg.status_code == 201
    user_id = reg.json()["id"]
    login = client.post("/api/v1/auth/login", json={"email": email, "password": "Password123"})
    assert login.status_code == 200
    return user_id, login.json()["access_token"]


def test_workspace_crud_and_owner_membership(client):
    _, token = _register_and_login(client, "owner@techgear.vn", "Owner TechGear")
    headers = {"Authorization": f"Bearer {token}"}

    create_res = client.post(
        "/api/v1/workspaces",
        json={"name": "TechGear VN", "slug": "techgear-vn", "business_type": "Electronics"},
        headers=headers,
    )
    assert create_res.status_code == 201
    ws = create_res.json()
    assert ws["slug"] == "techgear-vn"
    assert ws["role"] == "OWNER"

    list_res = client.get("/api/v1/workspaces", headers=headers)
    assert list_res.status_code == 200
    assert len(list_res.json()) == 1

    detail_res = client.get(f"/api/v1/workspaces/{ws['id']}", headers=headers)
    assert detail_res.status_code == 200
    assert detail_res.json()["name"] == "TechGear VN"

    patch_res = client.patch(
        f"/api/v1/workspaces/{ws['id']}",
        json={"name": "TechGear Vietnam"},
        headers=headers,
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["name"] == "TechGear Vietnam"


def test_multi_tenant_isolation_and_rbac(client, db_session):
    _, token_a = _register_and_login(client, "alice@techgear.vn", "Alice")
    user_b_id, token_b = _register_and_login(client, "bob@aurafashion.vn", "Bob")
    user_c_id, token_c = _register_and_login(client, "charlie@techgear.vn", "Charlie")

    headers_a = {"Authorization": f"Bearer {token_a}"}
    headers_b = {"Authorization": f"Bearer {token_b}"}
    headers_c = {"Authorization": f"Bearer {token_c}"}

    ws_a = client.post(
        "/api/v1/workspaces",
        json={"name": "TechGear VN", "slug": "techgear-vn", "business_type": "Electronics"},
        headers=headers_a,
    ).json()
    ws_b = client.post(
        "/api/v1/workspaces",
        json={"name": "Aura Fashion", "slug": "aura-fashion", "business_type": "Fashion"},
        headers=headers_b,
    ).json()

    # User A cannot list, view, update, or view members of Workspace B
    list_a = client.get("/api/v1/workspaces", headers=headers_a).json()
    assert [w["id"] for w in list_a] == [ws_a["id"]]
    assert client.get(f"/api/v1/workspaces/{ws_b['id']}", headers=headers_a).status_code == 403
    assert (
        client.patch(
            f"/api/v1/workspaces/{ws_b['id']}",
            json={"name": "Hacked"},
            headers=headers_a,
        ).status_code
        == 403
    )
    assert client.get(f"/api/v1/workspaces/{ws_b['id']}/members", headers=headers_a).status_code == 403

    # Add Charlie as AGENT in Workspace A -> can view workspace/members, CANNOT update workspace
    db_session.add(
        Membership(organization_id=UUID(ws_a["id"]), user_id=UUID(user_c_id), role="AGENT")
    )
    db_session.commit()

    assert client.get(f"/api/v1/workspaces/{ws_a['id']}", headers=headers_c).status_code == 200
    assert client.get(f"/api/v1/workspaces/{ws_a['id']}/members", headers=headers_c).status_code == 200
    assert (
        client.patch(
            f"/api/v1/workspaces/{ws_a['id']}",
            json={"name": "Agent Rename"},
            headers=headers_c,
        ).status_code
        == 403
    )

    # Promote Bob as ADMIN in Workspace A -> CAN update workspace A
    db_session.add(
        Membership(organization_id=UUID(ws_a["id"]), user_id=UUID(user_b_id), role="ADMIN")
    )
    db_session.commit()
    admin_patch = client.patch(
        f"/api/v1/workspaces/{ws_a['id']}",
        json={"name": "TechGear Updated By Admin"},
        headers=headers_b,
    )
    assert admin_patch.status_code == 200
    assert admin_patch.json()["name"] == "TechGear Updated By Admin"
