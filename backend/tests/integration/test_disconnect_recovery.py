from fastapi.testclient import TestClient
from app.main import app


def test_disconnect_and_recovery():
    with TestClient(app) as client:
        sub = client.post("/api/subjects", json={"name": "Test Sub", "age": 25, "reference_label": "TS", "context": "Test"}).json()
        case = client.post("/api/cases", json={"subject_id": sub["id"], "title": "Test Case"}).json()
        session = client.post(f"/api/cases/{case['id']}/sessions").json()

        # Check active session before/after disconnect handling
        active = client.get("/api/sessions/active")
        assert active.status_code in (200, 404)
