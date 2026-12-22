from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.db.models import Case, Document, Report, ReportExport
from app.db.repositories import Repository
from app.domain.contracts import CaseCreate
from app.errors import ArtifactCleanupError
from app.storage.artifacts import ArtifactStore


@dataclass
class DeleteResult:
 case_id: str
 documents_deleted: int
 reports_deleted: int
 artifacts_cleaned: int
 artifacts_failed: list[str]


class CaseService:
    def __init__(self, repository: Repository, store: ArtifactStore | None = None):
        self.repository = repository
        self.store = store

    def create_case(self, subject_id: str, title: str):
        return self.repository.create_case(subject_id, title)

    def create(self, payload: CaseCreate):
        return self.create_case(payload.subject_id, payload.title)

    def list(self):
        return self.repository.list_cases()

    def get(self, case_id: str):
        return self.repository.get_case(case_id)

    def get_snapshot(self, case_id: str):
        return self.repository.get_case_snapshot(case_id)

    def delete(self, case_id: str):
        from sqlalchemy import delete
        from app.db.models import (
            CaseSubjectSnapshot,
            Document,
            DocumentChunk,
            FusionSnapshot,
            ModalityObservation,
            Report,
            ReportExport,
            SessionEvent,
            SessionRecord,
            TranscriptSentence,
        )

        case = self.repository.get_case(case_id)
        db = self.repository.db
        paths = [document.stored_path for document in case.documents]

        report_records = db.scalars(select(Report).where(Report.case_id == case_id)).all()
        report_ids = [r.id for r in report_records]
        for r in report_records:
            if r.artifact_path:
                paths.append(r.artifact_path)

        if report_ids:
            exports = db.scalars(select(ReportExport).where(ReportExport.report_id.in_(report_ids))).all()
            for exp in exports:
                if exp.artifact_path:
                    paths.append(exp.artifact_path)

        db.expunge(case)

        session_ids = db.scalars(select(SessionRecord.id).where(SessionRecord.case_id == case_id)).all()
        if session_ids:
            db.execute(delete(SessionEvent).where(SessionEvent.session_id.in_(session_ids)))
            db.execute(delete(TranscriptSentence).where(TranscriptSentence.session_id.in_(session_ids)))
            db.execute(delete(ModalityObservation).where(ModalityObservation.session_id.in_(session_ids)))
            db.execute(delete(FusionSnapshot).where(FusionSnapshot.session_id.in_(session_ids)))
            db.execute(delete(SessionRecord).where(SessionRecord.case_id == case_id))

        report_ids = db.scalars(select(Report.id).where(Report.case_id == case_id)).all()
        if report_ids:
            db.execute(delete(ReportExport).where(ReportExport.report_id.in_(report_ids)))
            db.execute(delete(Report).where(Report.case_id == case_id))

        doc_ids = db.scalars(select(Document.id).where(Document.case_id == case_id)).all()
        if doc_ids:
            db.execute(delete(DocumentChunk).where(DocumentChunk.document_id.in_(doc_ids)))
            db.execute(delete(Document).where(Document.case_id == case_id))

        db.execute(delete(CaseSubjectSnapshot).where(CaseSubjectSnapshot.case_id == case_id))
        db.execute(delete(Case).where(Case.id == case_id))
        db.commit()

        if self.store:
            for path in paths:
                self.store.resolve(path).unlink(missing_ok=True)
            self.store.delete_case_tree(case_id)
        return case
