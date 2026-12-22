from fastapi.testclient import TestClient
from app.main import app


def test_full_case_to_report_workflow():
    with TestClient(app) as client:
        # 1. Create Subject
        sub_resp = client.post("/api/subjects", json={"name": "Jane Doe", "age": 30, "reference_label": "JD-01", "context": "Subject"})
        assert sub_resp.status_code in (200, 201)
        subject = sub_resp.json()

        # 2. Create Case
        case_resp = client.post("/api/cases", json={"subject_id": subject["id"], "title": "Investigation Alpha"})
        assert case_resp.status_code in (200, 201)
        case = case_resp.json()
        case_id = case["id"]

        # 3. Check readiness
        readiness_resp = client.get(f"/api/cases/{case_id}/readiness")
        assert readiness_resp.status_code == 200

        # 4. Create Session
        sess_resp = client.post(f"/api/cases/{case_id}/sessions")
        assert sess_resp.status_code in (200, 201)
        session = sess_resp.json()
        session_id = session["id"]

        # 5. End Session & Generate Report
        end_resp = client.post(f"/api/sessions/{session_id}/end")
        assert end_resp.status_code == 200
        end_data = end_resp.json()
        report_id = end_data["id"]

        # 6. Get Report
        report_resp = client.get(f"/api/reports/{report_id}")
        assert report_resp.status_code == 200

        # 7. Delete Case (Cascade Delete)
        del_resp = client.delete(f"/api/cases/{case_id}")
        assert del_resp.status_code in (200, 204)
