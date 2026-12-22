from datetime import datetime
from pydantic import BaseModel, ConfigDict


class SubjectSnapshotSchema(BaseModel):
    name: str
    age: int | None = None
    reference_label: str | None = None
    context: str | None = None


class EvidenceExcerptSchema(BaseModel):
    document_id: str | None = None
    page_number: int | None = None
    chunk_text: str | None = None
    score: float | None = None


class EvidenceFindingSchema(BaseModel):
    statement: str | None = None
    status: str
    mapped_class_label: str
    inconsistency_index: float | None = None
    excerpts: list[EvidenceExcerptSchema] = []
    verifier_confidence: float | None = None
    evidence_sufficiency: str
    eligible_for_fusion: bool
    exclusion_reason: str | None = None


class TranscriptReportItem(BaseModel):
    id: str
    sequence: int
    timestamp: float
    text: str
    evidence_status: str
    evidence: EvidenceFindingSchema | None = None


class FusionSnapshotSummary(BaseModel):
    fusion_index: float | None = None
    display_state: str
    modality_signals: dict = {}
    agreement: dict = {}
    rationale: str | None = None


class TimelineEventSchema(BaseModel):
    event_type: str
    payload: str | None = None
    timestamp: datetime


class ReportSnapshotSchema(BaseModel):
    report_id: str
    case_id: str
    case_title: str
    subject: SubjectSnapshotSchema
    session_id: str
    session_started_at: datetime | None = None
    session_completed_at: datetime
    fusion: FusionSnapshotSummary | None = None
    timeline: list[TimelineEventSchema] = []
    transcript: list[TranscriptReportItem] = []
    face_findings: list[dict] = []
    voice_findings: list[dict] = []
    evidence_findings: list[dict] = []
    fusion_series: list[float] = []
    ai_summary: dict | None = None
    warnings: list[str] = []


class ReportExportRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    report_id: str
    format: str
    status: str
    artifact_path: str
    error_message: str | None = None


class ReportRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    case_id: str
    payload_json: str | None
    artifact_path: str | None
    created_at: datetime
    exports: list[ReportExportRead] = []
