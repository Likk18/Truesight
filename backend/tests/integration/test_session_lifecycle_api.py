from fastapi.testclient import TestClient
from app.main import app


def test_session_lifecycle_api():
    with TestClient(app) as client:
        subject = client.post('/api/subjects', json={'name': 'Asha Rao'}).json()
        case = client.post('/api/cases', json={'subject_id': subject['id'], 'title': 'Interview'}).json()

        # Create session
        resp = client.post(f"/api/cases/{case['id']}/sessions")
        assert resp.status_code == 200
        data = resp.json()
        session_id = data["id"]
        assert data["state"] == "PREPARING"

        # Get session detail
        detail_resp = client.get(f"/api/sessions/{session_id}")
        assert detail_resp.status_code == 200
        assert detail_resp.json()["id"] == session_id

        # End session
        end_resp = client.post(f"/api/sessions/{session_id}/end")
        assert end_resp.status_code == 200
        assert "id" in end_resp.json()
