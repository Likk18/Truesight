from fastapi.testclient import TestClient


def test_report_export_downloads_and_retry(client: TestClient):
    sub_res = client.post("/api/subjects", json={"name": "Export Subject"})
    sub_id = sub_res.json()["id"]
    case_res = client.post("/api/cases", json={"subject_id": sub_id, "title": "Export Case"})
    case_id = case_res.json()["id"]
    sess_res = client.post(f"/api/cases/{case_id}/sessions")
    sess_id = sess_res.json()["id"]
    end_res = client.post(f"/api/sessions/{sess_id}/end")
    report_id = end_res.json()["id"]

    json_res = client.get(f"/api/reports/{report_id}/export/json")
    assert json_res.status_code == 200
    assert json_res.headers["content-type"].startswith("application/json")

    pdf_res = client.get(f"/api/reports/{report_id}/export/pdf")
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"].startswith("application/pdf")

    retry_res = client.post(f"/api/reports/{report_id}/export/pdf/retry")
    assert retry_res.status_code == 200
