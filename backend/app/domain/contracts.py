from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field
from app.domain.enums import CaseStatus, DocumentStatus


class SubjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    age: int | None = Field(default=None, ge=0, le=150)
    reference_label: str | None = Field(default=None, max_length=100)
    context: str | None = None


class SubjectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    age: int | None = Field(default=None, ge=0, le=150)
    reference_label: str | None = Field(default=None, max_length=100)
    context: str | None = None


class SubjectRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    age: int | None
    reference_label: str | None
    context: str | None
    created_at: datetime
    updated_at: datetime


class CaseCreate(BaseModel):
    subject_id: str
    title: str = Field(min_length=1, max_length=200)


class SubjectSnapshotRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    name: str
    age: int | None
    reference_label: str | None
    context: str | None


class DocumentSummary(BaseModel):
    total: int = 0
    indexed: int = 0
    indexing: int = 0
    failed: int = 0


class CaseRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    subject_id: str
    title: str
    status: CaseStatus
    created_at: datetime
    updated_at: datetime
    snapshot: SubjectSnapshotRead
    document_summary: DocumentSummary = DocumentSummary()


class DocumentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    case_id: str
    original_filename: str
    stored_path: str
    mime_type: str
    byte_size: int
    sha256: str
    status: DocumentStatus
    page_count: int | None
    chunk_count: int | None
    error_message: str | None
    created_at: datetime
    updated_at: datetime


class IndexRead(BaseModel):
    case_id: str
    status: str
    documents: list[DocumentRead]
