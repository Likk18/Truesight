from fastapi.testclient import TestClient
from app.main import app


def test_readiness_api_flow():
    with TestClient(app) as client:
        # 1. Create subject & case
        sub_res = client.post("/api/subjects", json={"name": "Readiness Subject"})
        subject_id = sub_res.json()["id"]

        case_res = client.post("/api/cases", json={"subject_id": subject_id, "title": "Readiness Case"})
        case_id = case_res.json()["id"]

        # 2. Check readiness (should be blocked due to no corpus)
        readiness_res = client.get(f"/api/cases/{case_id}/readiness")
        assert readiness_res.status_code == 200
        payload = readiness_res.json()
        assert payload["can_start"] is False
        assert payload["checks"]["case_corpus"]["status"] == "UNAVAILABLE"

        # 3. Check system readiness
        sys_res = client.get("/api/system/readiness")
        assert sys_res.status_code == 200
        assert "service" in sys_res.json()
