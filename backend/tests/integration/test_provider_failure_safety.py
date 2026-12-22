from fastapi.testclient import TestClient
from app.main import app


def test_provider_failure_safety():
    with TestClient(app) as client:
        response = client.get("/api/system/readiness")
        assert response.status_code == 200
        body = response.text
        assert "api_key" not in body.lower()
        assert "secret" not in body.lower()
