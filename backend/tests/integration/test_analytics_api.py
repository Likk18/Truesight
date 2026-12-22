from fastapi.testclient import TestClient
from app.main import app


def test_system_analytics_endpoints():
    with TestClient(app) as client:
        health_resp = client.get("/api/system/health")
        assert health_resp.status_code == 200
        health_data = health_resp.json()
        assert "database" in health_data
        assert "face_model" in health_data
        assert "voice_model" in health_data

        readiness_resp = client.get("/api/system/readiness")
        assert readiness_resp.status_code == 200
        readiness_data = readiness_resp.json()
        assert isinstance(readiness_data, list) or isinstance(readiness_data, dict)

        errors_resp = client.get("/api/analytics/recent-errors")
        assert errors_resp.status_code == 200
        assert isinstance(errors_resp.json(), list)
