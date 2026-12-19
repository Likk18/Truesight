from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session, selectinload
from app.db.models import Case, CaseSubjectSnapshot, Document, Subject
from app.domain.enums import CaseStatus, DocumentStatus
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
        case = Case(subject_id=subject.id, title=title, status=CaseStatus.PREPARING)
        case.snapshot = CaseSubjectSnapshot(name=subject.name, age=subject.age, reference_label=subject.reference_label, context=subject.context)
        self.db.add(case)
        self.db.commit()
        self.db.refresh(case)
        return self.get_case(case.id)

    def list_cases(self) -> list[Case]:
        return list(self.db.scalars(select(Case).options(selectinload(Case.snapshot)).order_by(Case.created_at.desc())))

    def get_case(self, case_id: str) -> Case:
        case = self.db.scalar(select(Case).options(selectinload(Case.snapshot), selectinload(Case.documents)).where(Case.id == case_id))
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
        self.db.commit()
        return documents
