from pathlib import Path

from fastapi.testclient import TestClient
from app.main import app
from app.config import settings


def test_multiple_pdf_uploads_and_index_status():
    with TestClient(app) as client:
        subject = client.post('/api/subjects', json={'name': 'Doc Subject'}).json()
        case = client.post('/api/cases', json={'subject_id': subject['id'], 'title': 'Docs'}).json()
        files = [('files', ('same.pdf', b'%PDF-1.7 one', 'application/pdf')), ('files', ('same.pdf', b'%PDF-1.7 two', 'application/pdf'))]
        response = client.post(f"/api/cases/{case['id']}/documents", files=files)
        assert response.status_code == 201
        documents = response.json()
        assert len(documents) == 2
        assert documents[0]['stored_path'] != documents[1]['stored_path']
        assert all((settings.data_dir / item['stored_path']).is_file() for item in documents)
        index = client.post(f"/api/cases/{case['id']}/index")
    assert index.status_code == 200
    assert index.json()['status'] == 'INDEXING'


def test_non_pdf_is_rejected_with_stable_error_shape():
    with TestClient(app) as client:
        subject = client.post('/api/subjects', json={'name': 'Doc Subject'}).json()
        case = client.post('/api/cases', json={'subject_id': subject['id'], 'title': 'Docs'}).json()
        response = client.post(f"/api/cases/{case['id']}/documents", files={'files': ('../../escape.txt', b'not pdf', 'text/plain')})
    assert response.status_code == 400
    assert response.json()['code'] == 'INVALID_DOCUMENT'
    assert 'details' in response.json()


def test_case_document_paths_use_server_generated_names():
    with TestClient(app) as client:
        subject = client.post('/api/subjects', json={'name': 'Path Subject'}).json()
        case = client.post('/api/cases', json={'subject_id': subject['id'], 'title': 'Paths'}).json()
        response = client.post(f"/api/cases/{case['id']}/documents", files={'files': ('../../same.pdf', b'%PDF-1.7', 'application/pdf')})
    stored_path = response.json()[0]['stored_path']
    assert Path(stored_path).parts[:2] == ('uploads', case['id'])
    assert Path(stored_path).name.endswith('.pdf')
    assert '..' not in Path(stored_path).parts
