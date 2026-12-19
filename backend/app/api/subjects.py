from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.engine import get_db
from app.db.repositories import Repository
from app.domain.contracts import SubjectCreate, SubjectRead, SubjectUpdate
from app.services.subject_service import SubjectService

router = APIRouter(prefix="/api/subjects", tags=["subjects"])


def service(db: Session = Depends(get_db)) -> SubjectService:
    return SubjectService(Repository(db))


@router.get("", response_model=list[SubjectRead])
def list_subjects(svc: SubjectService = Depends(service)):
    return svc.list()


@router.post("", response_model=SubjectRead, status_code=201)
def create_subject(payload: SubjectCreate, svc: SubjectService = Depends(service)):
    return svc.create(payload)


@router.patch("/{subject_id}", response_model=SubjectRead)
def update_subject(subject_id: str, payload: SubjectUpdate, svc: SubjectService = Depends(service)):
    return svc.update(subject_id, payload)


@router.delete("/{subject_id}", status_code=204)
def delete_subject(subject_id: str, svc: SubjectService = Depends(service)):
    svc.delete(subject_id)
