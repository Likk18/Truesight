from fastapi.testclient import TestClient
from sqlalchemy import select

from app.main import app
from app.db.engine import SessionLocal
from app.db.models import (
    Case,
    Document,
    FusionSnapshot,
    ModalityObservation,
    Report,
    ReportExport,
    SessionEvent,
    SessionRecord,
    TranscriptSentence,
)


def test_case_delete_removes_documents_and_all_dependent_rows():
    with TestClient(app) as client:
        subject = client.post('/api/subjects', json={'name': 'Delete Subject'}).json()
        case = client.post('/api/cases', json={'subject_id': subject['id'], 'title': 'Delete'}).json()
        client.post(f"/api/cases/{case['id']}/documents", files={'files': ('a.pdf', b'%PDF-1.7', 'application/pdf')})
        with SessionLocal() as db:
            session = SessionRecord(case_id=case['id'])
            db.add(session)
            db.flush()
            db.add_all([
                SessionEvent(session_id=session.id, event_type='started'),
                TranscriptSentence(session_id=session.id, text='sentence'),
                ModalityObservation(session_id=session.id, modality='voice'),
                FusionSnapshot(session_id=session.id, payload_json='{}'),
            ])
            report = Report(case_id=case['id'], artifact_path=f"reports/{case['id']}.json")
            db.add(report)
            db.flush()
            db.add(ReportExport(report_id=report.id, artifact_path=f"reports/{case['id']}.pdf"))
            db.commit()
        deleted = client.delete(f"/api/cases/{case['id']}")
        missing = client.get(f"/api/cases/{case['id']}")
    assert deleted.status_code == 204
    assert missing.status_code == 404
    with SessionLocal() as db:
        assert db.scalars(select(SessionRecord).where(SessionRecord.case_id == case['id'])).all() == []
        assert db.scalars(select(Report).where(Report.case_id == case['id'])).all() == []
        assert db.scalars(select(Document).where(Document.case_id == case['id'])).all() == []
        assert db.scalars(select(Case).where(Case.id == case['id'])).all() == []
