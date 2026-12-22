from pathlib import Path
from app.config import settings
from app.db.models import Document
from app.db.repositories import Repository
from app.domain.enums import DocumentStatus
from app.errors import InvalidDocumentError
from app.storage.artifacts import ArtifactStore
from app.storage.uploads import sha256, validate_pdf, write_atomic
from app.workers.evidence_worker import EvidenceWorker


class DocumentService:
    def __init__(self, repository: Repository, store: ArtifactStore):
        self.repository = repository
        self.store = store

    def upload(self, case_id: str, filename: str, content: bytes, mime_type: str):
        return self.upload_many(case_id, [(filename, content, mime_type)])[0]

    def upload_many(self, case_id: str, files: list[tuple[str, bytes, str]]):
        self.repository.get_case(case_id)
        try:
            for _, content, mime_type in files:
                validate_pdf(content, mime_type, settings.pdf_max_size_bytes)
        except ValueError as exc:
            raise InvalidDocumentError(str(exc), {"max_size_bytes": settings.pdf_max_size_bytes}) from exc

        written_paths = []
        try:
            for filename, content, mime_type in files:
                document_id = __import__("uuid").uuid4().hex
                path = self.store.new_document_path(case_id, document_id)
                write_atomic(path, content)
                written_paths.append(path)
                self.repository.db.add(Document(
                    case_id=case_id,
                    original_filename=Path(filename).name,
                    stored_path=str(path.relative_to(self.store.root)),
                    mime_type=mime_type,
                    byte_size=len(content),
                    sha256=sha256(content),
                    status=DocumentStatus.UPLOADED,
                ))
            self.repository.db.commit()
            return list(self.repository.list_documents(case_id))[-len(files):]
        except Exception:
            self.repository.db.rollback()
            for path in written_paths:
                path.unlink(missing_ok=True)
            raise

    def list(self, case_id: str):
        return self.repository.list_documents(case_id)

    def index(self, case_id: str):
        worker = EvidenceWorker(self.repository.db)
        worker.index_case(case_id)
        return self.repository.list_documents(case_id)

    def delete(self, document_id: str):
        document = self.repository.get_document(document_id)
        case_id = document.case_id
        self.repository.delete_document(document_id)
        self.store.resolve(document.stored_path).unlink(missing_ok=True)
        remaining = self.repository.list_documents(case_id)
        if not remaining:
            self.store.delete_case_index(case_id)
