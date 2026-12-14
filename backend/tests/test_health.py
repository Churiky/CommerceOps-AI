from unittest.mock import patch


def test_health_liveness(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_readiness_not_configured(client):
    with patch("app.api.v1.health.check_db_status", return_value="not_configured"):
        response = client.get("/api/v1/health/ready")
    assert response.status_code == 503
    assert response.json() == {"status": "not_ready", "database": "not_configured"}


def test_health_readiness_connected(client):
    with patch("app.api.v1.health.check_db_status", return_value="connected"):
        response = client.get("/api/v1/health/ready")
    assert response.status_code == 200
    assert response.json() == {"status": "ready", "database": "connected"}
