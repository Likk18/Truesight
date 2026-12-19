from fastapi import APIRouter, Depends, File, UploadFile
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


@router.post("/api/cases/{case_id}/documents", response_model=list[DocumentRead], status_code=201)
async def upload_documents(case_id: str, files: list[UploadFile] = File(...), svc: DocumentService = Depends(service)):
    result = []
    for file in files:
        try:
            result.append(svc.upload(case_id, file.filename or "document.pdf", await file.read(), file.content_type or ""))
        except ValueError as exc:
            from fastapi import HTTPException
            raise HTTPException(status_code=400, detail={"code": "INVALID_DOCUMENT", "message": str(exc), "details": {}}) from exc
    return result


@router.get("/api/cases/{case_id}/documents", response_model=list[DocumentRead])
def list_documents(case_id: str, svc: DocumentService = Depends(service)):
    return svc.list(case_id)


@router.post("/api/cases/{case_id}/index", response_model=IndexRead)
def index_documents(case_id: str, svc: DocumentService = Depends(service)):
    docs = svc.index(case_id)
    return {"case_id": case_id, "status": "INDEXING", "documents": docs}


@router.get("/api/cases/{case_id}/index", response_model=IndexRead)
def index_status(case_id: str, svc: DocumentService = Depends(service)):
    docs = svc.list(case_id)
    status = "INDEXED" if docs and all(str(d.status) == "INDEXED" for d in docs) else ("INDEXING" if any(str(d.status) == "INDEXING" for d in docs) else "UPLOADED")
    return {"case_id": case_id, "status": status, "documents": docs}


@router.delete("/api/documents/{document_id}", status_code=204)
def delete_document(document_id: str, svc: DocumentService = Depends(service)):
    svc.delete(document_id)
