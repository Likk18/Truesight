export interface SubjectSnapshotSchema {
  name: string;
  age?: number | null;
  reference_label?: string | null;
  context?: string | null;
}

export interface EvidenceExcerptSchema {
  document_id?: string | null;
  page_number?: number | null;
  chunk_text?: string | null;
  score?: number | null;
}

export interface EvidenceFindingSchema {
  statement?: string | null;
  status: string;
  mapped_class_label: string;
  inconsistency_index?: number | null;
  excerpts: EvidenceExcerptSchema[];
  verifier_confidence?: number | null;
  evidence_sufficiency: string;
  eligible_for_fusion: boolean;
  exclusion_reason?: string | null;
}

export interface TranscriptReportItem {
  id: string;
  sequence: number;
  timestamp: number;
  text: string;
  evidence_status: string;
  evidence?: EvidenceFindingSchema | null;
}

export interface FusionSnapshotSummary {
  fusion_index?: number | null;
  display_state: string;
  modality_signals?: Record<string, any>;
  agreement?: Record<string, any>;
  rationale?: string | null;
}

export interface TimelineEventSchema {
  event_type: string;
  payload?: string | null;
  timestamp: string;
}

export interface ReportSnapshotSchema {
  report_id: string;
  case_id: string;
  case_title: string;
  subject: SubjectSnapshotSchema;
  session_id: string;
  session_started_at?: string | null;
  session_completed_at: string;
  fusion?: FusionSnapshotSummary | null;
  timeline: TimelineEventSchema[];
  transcript: TranscriptReportItem[];
  face_findings: any[];
  voice_findings: any[];
  ai_summary?: {
    executive_summary?: string;
    key_observations?: string[];
    follow_up_questions?: string[];
    generated_by?: string;
  } | null;
  warnings: string[];
}

export interface ReportExportRead {
  id: string;
  report_id: string;
  format: string;
  status: string;
  artifact_path: string;
  error_message?: string | null;
}

export interface ReportRead {
  id: string;
  case_id: string;
  payload_json?: string | null;
  artifact_path?: string | null;
  created_at: string;
  exports: ReportExportRead[];
}
