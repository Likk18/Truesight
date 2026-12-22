from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session
from app.config import settings
from app.db.engine import get_db
from app.db.repositories import Repository
from app.domain.contracts import DocumentRead, IndexRead
from app.services.document_service import DocumentService
from app.storage.artifacts import ArtifactStore

router = APIRouter(tags=["documents"])


def service(db: Session = Depends(get_db)) -> DocumentService:
    return DocumentService(Repository(db), ArtifactStore(settings.data_dir))


def _evaluate_index_status(docs) -> str:
    if not docs:
        return "UPLOADED"
    if any(str(d.status) == "FAILED" for d in docs):
        return "FAILED"
    if all(str(d.status) == "INDEXED" for d in docs):
        return "INDEXED"
    if any(str(d.status) == "INDEXING" for d in docs):
        return "INDEXING"
    return "UPLOADED"


@router.post("/api/cases/{case_id}/documents", response_model=list[DocumentRead], status_code=201)
async def upload_documents(case_id: str, files: list[UploadFile] = File(...), svc: DocumentService = Depends(service)):
    payloads = []
    for file in files:
        payloads.append((file.filename or "document.pdf", await file.read(), file.content_type or ""))
    return svc.upload_many(case_id, payloads)


@router.get("/api/cases/{case_id}/documents", response_model=list[DocumentRead])
def list_documents(case_id: str, svc: DocumentService = Depends(service)):
    return svc.list(case_id)


@router.post("/api/cases/{case_id}/index", response_model=IndexRead)
def index_documents(case_id: str, svc: DocumentService = Depends(service)):
    try:
        docs = svc.index(case_id)
    except Exception as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    status = _evaluate_index_status(docs)
    return {"case_id": case_id, "status": status, "documents": docs}


@router.get("/api/cases/{case_id}/index", response_model=IndexRead)
def index_status(case_id: str, svc: DocumentService = Depends(service)):
    docs = svc.list(case_id)
    status = _evaluate_index_status(docs)
    return {"case_id": case_id, "status": status, "documents": docs}


@router.delete("/api/documents/{document_id}", status_code=204)
def delete_document(document_id: str, svc: DocumentService = Depends(service)):
    svc.delete(document_id)
