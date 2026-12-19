from fastapi.testclient import TestClient
from app.main import app


def test_subject_and_case_api_preserves_snapshot():
    with TestClient(app) as client:
        subject = client.post('/api/subjects', json={'name': 'Asha Rao', 'age': 34, 'reference_label': 'SR-01', 'context': 'Witness'}).json()
        assert client.get('/api/subjects').status_code == 200
        case_response = client.post('/api/cases', json={'subject_id': subject['id'], 'title': 'Interview 01'})
        assert case_response.status_code == 201
        case = case_response.json()
        assert client.get('/api/cases').status_code == 200
        assert client.get(f"/api/cases/{case['id']}").json()['document_summary']['total'] == 0
        updated = client.patch(f"/api/subjects/{subject['id']}", json={'name': 'Changed Name', 'age': 35}).json()
        snapshot = client.get(f"/api/cases/{case['id']}/subject-snapshot").json()
    assert updated['name'] == 'Changed Name'
    assert snapshot['name'] == 'Asha Rao'
    assert snapshot['age'] == 34


def test_unknown_subject_and_case_return_domain_404():
    with TestClient(app) as client:
        assert client.post('/api/cases', json={'subject_id': 'missing', 'title': 'Nope'}).status_code == 404
        response = client.get('/api/cases/missing')
    assert response.status_code == 404
    assert response.json()['code'] == 'NOT_FOUND'
