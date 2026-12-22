from fastapi.testclient import TestClient


def test_report_api_flow(client: TestClient):
    sub_res = client.post("/api/subjects", json={"name": "Api Subject"})
    sub_id = sub_res.json()["id"]

    case_res = client.post("/api/cases", json={"subject_id": sub_id, "title": "Api Case"})
    case_id = case_res.json()["id"]

    sess_res = client.post(f"/api/cases/{case_id}/sessions")
    sess_id = sess_res.json()["id"]

    end_res = client.post(f"/api/sessions/{sess_id}/end")
    assert end_res.status_code == 200
    report_id = end_res.json()["id"]

    list_res = client.get("/api/reports")
    assert list_res.status_code == 200
    assert any(r["id"] == report_id for r in list_res.json())

    get_res = client.get(f"/api/reports/{report_id}")
    assert get_res.status_code == 200
    assert get_res.json()["case_id"] == case_id

    status_res = client.get(f"/api/reports/{report_id}/status")
    assert status_res.status_code == 200
    assert status_res.json()["report_id"] == report_id
