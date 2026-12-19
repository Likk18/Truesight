from app.errors import InvalidDocumentError
from app.db.models import Document
from app.domain.enums import DocumentStatus
from app.db.repositories import Repository
from app.services.document_service import DocumentService
from app.storage.artifacts import ArtifactStore
from app.storage.uploads import validate_pdf
import pytest


def test_validate_pdf_requires_signature_and_mime_type():
    assert validate_pdf(b"%PDF-1.7\nbody", "application/pdf") is True
    with pytest.raises(ValueError):
        validate_pdf(b"not pdf", "application/pdf")
    with pytest.raises(ValueError):
        validate_pdf(b"%PDF-1.7", "text/plain")


def test_validate_pdf_uses_configured_size_limit():
    with pytest.raises(ValueError):
        validate_pdf(b"%PDF-1.7\nbody", "application/pdf", max_size=5)


def test_artifact_store_rejects_paths_outside_data(tmp_path):
    store = ArtifactStore(tmp_path)
    with pytest.raises(ValueError):
        store.resolve("../escape.txt")


def test_upload_batch_is_atomic_when_a_file_is_invalid(repository, tmp_path):
    subject = repository.create_subject("Upload Subject")
    case = repository.create_case(subject.id, "Upload Case")
    service = DocumentService(repository, ArtifactStore(tmp_path))

    with pytest.raises(InvalidDocumentError):
        service.upload_many(case.id, [
            ("valid.pdf", b"%PDF-1.7 valid", "application/pdf"),
            ("invalid.txt", b"not a pdf", "text/plain"),
        ])

    assert repository.list_documents(case.id) == []
    assert not (tmp_path / "uploads" / case.id).exists()


def test_delete_document_invalidates_case_index(repository, tmp_path):
    subject = repository.create_subject("Index Subject")
    case = repository.create_case(subject.id, "Index Case")
    service = DocumentService(repository, ArtifactStore(tmp_path))
    document = service.upload(case.id, "source.pdf", b"%PDF-1.7 source", "application/pdf")
    index_dir = tmp_path / "indexes" / case.id
    index_dir.mkdir(parents=True)
    (index_dir / "chunks.json").write_text("{}")

    service.delete(document.id)

    assert not index_dir.exists()
    assert repository.db.get(Document, document.id) is None
