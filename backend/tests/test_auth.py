from datetime import timedelta


def test_register_and_login_flow(client):
    reg_res = client.post(
        "/api/v1/auth/register",
        json={
            "email": "  Owner@TechGear.vn ",
            "password": "Password123",
            "full_name": "Nguyen Van A",
        },
    )
    assert reg_res.status_code == 201
    user_data = reg_res.json()
    assert user_data["email"] == "owner@techgear.vn"
    assert "password_hash" not in user_data

    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": "owner@techgear.vn", "password": "Password123"},
    )
    assert login_res.status_code == 200
    token_data = login_res.json()
    assert token_data["token_type"] == "bearer"
    assert token_data["access_token"]

    me_res = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token_data['access_token']}"},
    )
    assert me_res.status_code == 200
    assert me_res.json()["email"] == "owner@techgear.vn"


def test_register_validation_and_duplicate_email(client):
    bad_email = client.post(
        "/api/v1/auth/register",
        json={"email": "not-an-email", "password": "Password123", "full_name": "Test User"},
    )
    assert bad_email.status_code == 422

    weak_pw = client.post(
        "/api/v1/auth/register",
        json={"email": "a@example.com", "password": "short", "full_name": "Test User"},
    )
    assert weak_pw.status_code == 422

    client.post(
        "/api/v1/auth/register",
        json={"email": "dup@example.com", "password": "Password123", "full_name": "Test User"},
    )
    dup_res = client.post(
        "/api/v1/auth/register",
        json={"email": "DUP@example.com", "password": "Password123", "full_name": "Test User 2"},
    )
    assert dup_res.status_code == 409


def test_login_failures_and_invalid_tokens(client):
    client.post(
        "/api/v1/auth/register",
        json={"email": "user@example.com", "password": "Password123", "full_name": "User"},
    )
    wrong_pw = client.post(
        "/api/v1/auth/login",
        json={"email": "user@example.com", "password": "WrongPassword1"},
    )
    assert wrong_pw.status_code == 401

    unknown = client.post(
        "/api/v1/auth/login",
        json={"email": "nobody@example.com", "password": "Password123"},
    )
    assert unknown.status_code == 401

    invalid_token = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer invalid.jwt.token"},
    )
    assert invalid_token.status_code == 401


def test_expired_token_rejected(client):
    from app.core.security import create_access_token

    reg = client.post(
        "/api/v1/auth/register",
        json={"email": "exp@example.com", "password": "Password123", "full_name": "Expired User"},
    )
    user_id = reg.json()["id"]
    expired = create_access_token(subject=user_id, expires_delta=timedelta(seconds=-5))

    res = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {expired}"})
    assert res.status_code == 401
