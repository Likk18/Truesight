from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.engine import get_db
from app.db.repositories import Repository
from app.domain.contracts import CaseCreate, CaseRead, SubjectSnapshotRead
from app.services.case_service import CaseService
from app.config import settings
from app.storage.artifacts import ArtifactStore
from app.domain.contracts import DocumentSummary

router = APIRouter(prefix="/api/cases", tags=["cases"])


def service(db: Session = Depends(get_db)) -> CaseService:
    return CaseService(Repository(db), ArtifactStore(settings.data_dir))


def as_read(case):
    docs = getattr(case, "documents", [])
    snapshot = case.snapshot
    return CaseRead.model_validate({
        "id": case.id,
        "subject_id": case.subject_id,
        "title": case.title,
        "status": case.status,
        "created_at": case.created_at,
        "updated_at": case.updated_at,
        "snapshot": snapshot,
        "document_summary": DocumentSummary(
            total=len(docs),
            indexed=sum(d.status == "INDEXED" for d in docs),
            indexing=sum(d.status == "INDEXING" for d in docs),
            failed=sum(d.status == "FAILED" for d in docs)
        )
    })


@router.get("", response_model=list[CaseRead])
def list_cases(svc: CaseService = Depends(service)):
    return [as_read(case) for case in svc.list()]


@router.post("", response_model=CaseRead, status_code=201)
def create_case(payload: CaseCreate, svc: CaseService = Depends(service)):
    return as_read(svc.create(payload))


@router.get("/{case_id}", response_model=CaseRead)
def get_case(case_id: str, svc: CaseService = Depends(service)):
    return as_read(svc.get(case_id))


@router.get("/{case_id}/subject-snapshot", response_model=SubjectSnapshotRead)
def get_snapshot(case_id: str, svc: CaseService = Depends(service)):
    return svc.get_snapshot(case_id)


@router.delete("/{case_id}", status_code=204)
def delete_case(case_id: str, svc: CaseService = Depends(service)):
    svc.delete(case_id)
