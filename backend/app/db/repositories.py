from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session, selectinload
from app.db.models import Case, CaseSubjectSnapshot, Document, Report, ReportExport, SessionRecord, SessionEvent, Subject, ModalityObservation, TranscriptSentence, FusionSnapshot, new_id
from app.domain.enums import CaseStatus, DocumentStatus, SessionState
from app.errors import ConflictError, NotFoundError


class Repository:
    def __init__(self, db: Session):
        self.db = db

    def create_subject(self, name: str, age: int | None = None, reference_label: str | None = None, context: str | None = None) -> Subject:
        subject = Subject(name=name, age=age, reference_label=reference_label, context=context)
        self.db.add(subject)
        self.db.commit()
        self.db.refresh(subject)
        return subject

    def list_subjects(self) -> list[Subject]:
        return list(self.db.scalars(select(Subject).order_by(Subject.created_at.desc())))

    def get_subject(self, subject_id: str) -> Subject:
        subject = self.db.get(Subject, subject_id)
        if not subject:
            raise NotFoundError("Subject not found", {"subject_id": subject_id})
        return subject

    def update_subject(self, subject_id: str, **changes: object) -> Subject:
        subject = self.get_subject(subject_id)
        for key, value in changes.items():
            if value is not None or key in {"age", "reference_label", "context"}:
                setattr(subject, key, value)
        self.db.commit()
        self.db.refresh(subject)
        return subject

    def delete_subject(self, subject_id: str) -> None:
        subject = self.get_subject(subject_id)
        if self.db.scalar(select(func.count(Case.id)).where(Case.subject_id == subject_id)):
            raise ConflictError("Subject cannot be deleted while cases reference it", {"subject_id": subject_id})
        self.db.delete(subject)
        self.db.commit()

    def create_case(self, subject_id: str, title: str) -> Case:
        subject = self.get_subject(subject_id)
        cid = new_id()
        snapshot = CaseSubjectSnapshot(case_id=cid, name=subject.name, age=subject.age, reference_label=subject.reference_label, context=subject.context)
        case = Case(id=cid, subject_id=subject.id, title=title, status=CaseStatus.PREPARING, snapshot=snapshot)
        self.db.add(case)
        self.db.add(snapshot)
        self.db.commit()
        self.db.refresh(case)
        return self.get_case(case.id)

    def list_cases(self) -> list[Case]:
        return list(self.db.scalars(select(Case).options(selectinload(Case.snapshot), selectinload(Case.documents)).order_by(Case.created_at.desc())))

    def get_case(self, case_id: str) -> Case:
        case = self.db.scalar(
            select(Case)
            .options(
                selectinload(Case.snapshot),
                selectinload(Case.documents),
                selectinload(Case.sessions).selectinload(SessionRecord.events),
                selectinload(Case.sessions).selectinload(SessionRecord.sentences),
                selectinload(Case.sessions).selectinload(SessionRecord.observations),
                selectinload(Case.sessions).selectinload(SessionRecord.fusion_snapshots),
                selectinload(Case.reports).selectinload(Report.exports),
            )
            .where(Case.id == case_id)
        )
        if not case:
            raise NotFoundError("Case not found", {"case_id": case_id})
        return case

    def get_case_snapshot(self, case_id: str) -> CaseSubjectSnapshot:
        case = self.get_case(case_id)
        return case.snapshot

    def delete_case(self, case_id: str) -> Case:
        case = self.get_case(case_id)
        self.db.delete(case)
        self.db.commit()
        return case

    def list_documents(self, case_id: str) -> list[Document]:
        self.get_case(case_id)
        return list(self.db.scalars(select(Document).where(Document.case_id == case_id).order_by(Document.created_at)))

    def get_document(self, document_id: str) -> Document:
        document = self.db.get(Document, document_id)
        if not document:
            raise NotFoundError("Document not found", {"document_id": document_id})
        return document

    def add_document(self, **kwargs: object) -> Document:
        document = Document(**kwargs)
        self.db.add(document)
        self.db.commit()
        self.db.refresh(document)
        return document

    def delete_document(self, document_id: str) -> Document:
        document = self.get_document(document_id)
        self.db.delete(document)
        self.db.commit()
        return document

    def set_case_documents_status(self, case_id: str, status: DocumentStatus) -> list[Document]:
        documents = self.list_documents(case_id)
        for document in documents:
            document.status = status
            if status in (DocumentStatus.INDEXED, DocumentStatus.INDEXING):
                document.error_message = None
        self.db.commit()
        return documents

    def create_session(self, case_id: str) -> SessionRecord:
        self.get_case(case_id)
        session = SessionRecord(case_id=case_id, state=SessionState.PREPARING)
        self.db.add(session)
        self.db.commit()
        self.db.refresh(session)
        return session

    def get_session(self, session_id: str) -> SessionRecord:
        session = self.db.scalar(
            select(SessionRecord)
            .options(
                selectinload(SessionRecord.events),
                selectinload(SessionRecord.sentences),
                selectinload(SessionRecord.observations),
                selectinload(SessionRecord.fusion_snapshots),
            )
            .where(SessionRecord.id == session_id)
        )
        if not session:
            raise NotFoundError("Session not found", {"session_id": session_id})
        return session

    def update_session_state(self, session_id: str, state: SessionState) -> SessionRecord:
        session = self.get_session(session_id)
        session.state = state
        self.db.commit()
        self.db.refresh(session)
        return session

    def get_active_session(self) -> SessionRecord | None:
        return self.db.scalar(
            select(SessionRecord)
            .options(
                selectinload(SessionRecord.events),
                selectinload(SessionRecord.sentences),
                selectinload(SessionRecord.observations),
                selectinload(SessionRecord.fusion_snapshots),
            )
            .where(SessionRecord.state.in_([SessionState.LIVE, SessionState.PAUSED, SessionState.STARTING]))
            .order_by(SessionRecord.created_at.desc())
            .limit(1)
        )

    def log_session_event(self, session_id: str, event_type: str, payload: str | None = None) -> SessionEvent:
        event = SessionEvent(session_id=session_id, event_type=event_type, payload_json=payload)
        self.db.add(event)
        self.db.commit()
        return event

    def create_report_for_session(self, case_id: str, session_id: str) -> Report:
        existing = self.db.scalar(select(Report).where(Report.case_id == case_id))
        if existing:
            return existing
        report = Report(case_id=case_id, payload_json='{"status": "completed"}')
        self.db.add(report)
        self.db.commit()
        self.db.refresh(report)
        return report

    def list_reports(self) -> list[Report]:
        return list(self.db.scalars(select(Report).options(selectinload(Report.exports)).order_by(Report.created_at.desc())))

    def get_report(self, report_id: str) -> Report:
        report = self.db.scalar(
            select(Report)
            .options(selectinload(Report.exports), selectinload(Report.case).selectinload(Case.snapshot))
            .where(Report.id == report_id)
        )
        if not report:
            raise NotFoundError("Report not found", {"report_id": report_id})
        return report

    def create_report(self, case_id: str, payload_json: str, artifact_path: str | None = None) -> Report:
        existing = self.db.scalar(select(Report).where(Report.case_id == case_id))
        if existing:
            existing.payload_json = payload_json
            existing.artifact_path = artifact_path
            self.db.commit()
            self.db.refresh(existing)
            return existing
        report = Report(case_id=case_id, payload_json=payload_json, artifact_path=artifact_path)
        self.db.add(report)
        self.db.commit()
        self.db.refresh(report)
        return report

    def add_report_export(self, report_id: str, format: str, status: str, artifact_path: str, error_message: str | None = None) -> ReportExport:
        existing = self.db.scalar(select(ReportExport).where(ReportExport.report_id == report_id, ReportExport.format == format))
        if existing:
            existing.status = status
            existing.artifact_path = artifact_path
            existing.error_message = error_message
            self.db.commit()
            self.db.refresh(existing)
            return existing
        export = ReportExport(report_id=report_id, format=format, status=status, artifact_path=artifact_path, error_message=error_message)
        self.db.add(export)
        self.db.commit()
        self.db.refresh(export)
        return export

    def add_observation(self, session_id: str, modality: str, payload_json: str) -> ModalityObservation:
        obs = ModalityObservation(session_id=session_id, modality=modality, payload_json=payload_json)
        self.db.add(obs)
        self.db.commit()
        self.db.refresh(obs)
        return obs

    def add_modality_observation(self, session_id: str, modality: str, payload_json: str) -> ModalityObservation:
        return self.add_observation(session_id, modality, payload_json)

    def add_transcript_sentence(self, session_id: str, sequence: int, text: str, timestamp: float, evidence_status: str = "PENDING") -> TranscriptSentence:
        sentence = TranscriptSentence(session_id=session_id, sequence=sequence, text=text, timestamp=timestamp, evidence_status=evidence_status)
        self.db.add(sentence)
        self.db.commit()
        self.db.refresh(sentence)
        return sentence

    def list_transcript_sentences(self, session_id: str) -> list[TranscriptSentence]:
        return list(self.db.scalars(select(TranscriptSentence).where(TranscriptSentence.session_id == session_id).order_by(TranscriptSentence.sequence)))

    def list_modality_observations(self, session_id: str) -> list[ModalityObservation]:
        return list(self.db.scalars(select(ModalityObservation).where(ModalityObservation.session_id == session_id)))

    def update_transcript_sentence_status(self, sentence_id: str, status: str) -> TranscriptSentence | None:
        sentence = self.db.get(TranscriptSentence, sentence_id)
        if sentence:
            sentence.evidence_status = status
            self.db.commit()
            self.db.refresh(sentence)
        return sentence

    def add_fusion_snapshot(self, session_id: str, payload_json: str) -> FusionSnapshot:
        snapshot = FusionSnapshot(session_id=session_id, payload_json=payload_json)
        self.db.add(snapshot)
        self.db.commit()
        self.db.refresh(snapshot)
        return snapshot

