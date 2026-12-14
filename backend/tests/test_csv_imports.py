from app.services.csv_import_service import MAX_CSV_BYTES


def _setup_owner(client, email: str, slug: str):
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password123", "full_name": "CSV Owner"},
    )
    tok = client.post("/api/v1/auth/login", json={"email": email, "password": "Password123"}).json()[
        "access_token"
    ]
    headers = {"Authorization": f"Bearer {tok}"}
    ws_id = client.post(
        "/api/v1/workspaces",
        json={"name": "CSV Store", "slug": slug, "business_type": "Retail"},
        headers=headers,
    ).json()["id"]
    return ws_id, headers


def test_csv_import_preview_commit_duplicates_and_errors(client):
    ws_id, headers = _setup_owner(client, "csv@techgear.vn", "csv-techgear")

    csv_content = (
        "external_id,full_name,email,phone,city\n"
        "CUST-1,Nguyen Van A,a@example.com,0901111111,Hanoi\n"
        "CUST-2,,missingname@example.com,0902222222,HCMC\n"
        "CUST-1,Duplicate Ext,dup@example.com,0903333333,Danang\n"
    ).encode("utf-8")

    # Preview (dry_run=true)
    preview = client.post(
        f"/api/v1/workspaces/{ws_id}/imports/csv?entity_type=customers&dry_run=true",
        files={"file": ("customers.csv", csv_content, "text/csv")},
        headers=headers,
    )
    assert preview.status_code == 200
    pdata = preview.json()
    assert pdata["dry_run"] is True
    assert pdata["total_rows"] == 3
    assert pdata["imported_rows"] == 0
    assert pdata["failed_rows"] == 1
    assert pdata["skipped_rows"] == 1

    # Commit (dry_run=false)
    commit = client.post(
        f"/api/v1/workspaces/{ws_id}/imports/csv?entity_type=customers&dry_run=false",
        files={"file": ("customers.csv", csv_content, "text/csv")},
        headers=headers,
    )
    assert commit.status_code == 200
    cdata = commit.json()
    assert cdata["imported_rows"] == 1
    assert cdata["failed_rows"] == 1
    assert cdata["skipped_rows"] == 1


def test_csv_import_invalid_headers_oversized_and_cross_tenant(client):
    ws_a, h_a = _setup_owner(client, "csv_a@techgear.vn", "csv-a")
    _, h_b = _setup_owner(client, "csv_b@aura.vn", "csv-b")

    bad_header = client.post(
        f"/api/v1/workspaces/{ws_a}/imports/csv?entity_type=products&dry_run=true",
        files={"file": ("bad.csv", b"wrong_col1,wrong_col2\n1,2\n", "text/csv")},
        headers=h_a,
    )
    assert bad_header.status_code == 400

    oversized = client.post(
        f"/api/v1/workspaces/{ws_a}/imports/csv?entity_type=customers&dry_run=true",
        files={"file": ("big.csv", b"x" * (MAX_CSV_BYTES + 10), "text/csv")},
        headers=h_a,
    )
    assert oversized.status_code == 413

    cross_tenant = client.post(
        f"/api/v1/workspaces/{ws_a}/imports/csv?entity_type=customers&dry_run=true",
        files={"file": ("ok.csv", b"full_name\nTest\n", "text/csv")},
        headers=h_b,
    )
    assert cross_tenant.status_code == 403
