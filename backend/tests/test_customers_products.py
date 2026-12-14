def _auth_headers(client, email: str, name: str = "User") -> tuple[str, dict[str, str]]:
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password123", "full_name": name},
    )
    user_id = reg.json()["id"]
    token = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "Password123"},
    ).json()["access_token"]
    return user_id, {"Authorization": f"Bearer {token}"}


def _create_ws(client, headers, name: str, slug: str) -> str:
    res = client.post(
        "/api/v1/workspaces",
        json={"name": name, "slug": slug, "business_type": "E-commerce"},
        headers=headers,
    )
    assert res.status_code == 201
    return res.json()["id"]


def test_customer_crud_search_pagination_and_tenant_isolation(client):
    _, h_a = _auth_headers(client, "owner_a@techgear.vn", "Owner A")
    _, h_b = _auth_headers(client, "owner_b@aura.vn", "Owner B")
    ws_a = _create_ws(client, h_a, "TechGear VN", "techgear-vn")
    ws_b = _create_ws(client, h_b, "Aura Fashion", "aura-fashion")

    c1 = client.post(
        f"/api/v1/workspaces/{ws_a}/customers",
        json={"full_name": "Nguyen Van An", "email": "AN@GMAIL.COM", "phone": "0901234567"},
        headers=h_a,
    )
    assert c1.status_code == 201
    assert c1.json()["email"] == "an@gmail.com"

    # Duplicate email in same workspace rejected
    dup = client.post(
        f"/api/v1/workspaces/{ws_a}/customers",
        json={"full_name": "Nguyen Van An 2", "email": "an@gmail.com"},
        headers=h_a,
    )
    assert dup.status_code == 409

    # Second customer + search + pagination
    client.post(
        f"/api/v1/workspaces/{ws_a}/customers",
        json={"full_name": "Tran Thi Binh", "email": "binh@gmail.com"},
        headers=h_a,
    )
    search_res = client.get(
        f"/api/v1/workspaces/{ws_a}/customers?search=Binh&page=1&page_size=1",
        headers=h_a,
    )
    assert search_res.status_code == 200
    assert search_res.json()["total"] == 1
    assert search_res.json()["items"][0]["full_name"] == "Tran Thi Binh"

    # Update customer
    upd = client.patch(
        f"/api/v1/workspaces/{ws_a}/customers/{c1.json()['id']}",
        json={"city": "Ho Chi Minh"},
        headers=h_a,
    )
    assert upd.status_code == 200
    assert upd.json()["city"] == "Ho Chi Minh"

    # Cross-tenant access denied
    assert client.get(f"/api/v1/workspaces/{ws_a}/customers", headers=h_b).status_code == 403
    assert (
        client.get(f"/api/v1/workspaces/{ws_a}/customers/{c1.json()['id']}", headers=h_b).status_code
        == 403
    )
    assert client.get(f"/api/v1/workspaces/{ws_b}/customers", headers=h_b).json()["total"] == 0


def test_product_crud_filters_duplicate_sku_and_isolation(client):
    _, h_a = _auth_headers(client, "prod_a@techgear.vn", "Owner A")
    _, h_b = _auth_headers(client, "prod_b@aura.vn", "Owner B")
    ws_a = _create_ws(client, h_a, "TechGear VN", "techgear-vn")
    _create_ws(client, h_b, "Aura Fashion", "aura-fashion")

    p1 = client.post(
        f"/api/v1/workspaces/{ws_a}/products",
        json={"sku": "TG-MOUSE-01", "name": "Wireless Mouse", "category": "Peripherals", "price": "350000.00"},
        headers=h_a,
    )
    assert p1.status_code == 201
    assert p1.json()["sku"] == "TG-MOUSE-01"

    # Duplicate SKU in same workspace
    dup = client.post(
        f"/api/v1/workspaces/{ws_a}/products",
        json={"sku": "TG-MOUSE-01", "name": "Mouse 2", "price": "100000.00"},
        headers=h_a,
    )
    assert dup.status_code == 409

    client.post(
        f"/api/v1/workspaces/{ws_a}/products",
        json={"sku": "TG-KB-01", "name": "Mechanical Keyboard", "category": "Keyboards", "price": "1200000.00", "is_active": False},
        headers=h_a,
    )

    cat_res = client.get(f"/api/v1/workspaces/{ws_a}/products?category=Peripherals", headers=h_a)
    assert cat_res.status_code == 200
    assert cat_res.json()["total"] == 1

    upd = client.patch(
        f"/api/v1/workspaces/{ws_a}/products/{p1.json()['id']}",
        json={"price": "390000.00"},
        headers=h_a,
    )
    assert upd.status_code == 200
    assert upd.json()["price"] == "390000.00"

    assert client.get(f"/api/v1/workspaces/{ws_a}/products", headers=h_b).status_code == 403
