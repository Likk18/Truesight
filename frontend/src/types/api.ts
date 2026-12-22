export interface SubjectRead {
  id: string;
  name: string;
  age?: number | null;
  reference_label?: string | null;
  context?: string | null;
  created_at: string;
  updated_at: string;
}

export interface SubjectCreate {
  name: string;
  age?: number | null;
  reference_label?: string | null;
  context?: string | null;
}

export interface SubjectUpdate {
  name?: string | null;
  age?: number | null;
  reference_label?: string | null;
  context?: string | null;
}

export interface SubjectSnapshotRead {
  id: string;
  subject_id: string;
  name: string;
  age?: number | null;
  reference_label?: string | null;
  context?: string | null;
  snapshot_at: string;
}

export interface DocumentSummary {
  total: number;
  indexed: number;
  indexing: number;
  failed: number;
}

export interface CaseRead {
  id: string;
  subject_id: string;
  title: string;
  status: string;
  created_at: string;
  updated_at: string;
  snapshot: SubjectSnapshotRead;
  document_summary: DocumentSummary;
}

export interface CaseCreate {
  subject_id: string;
  title: string;
}

export interface DocumentRead {
  id: string;
  case_id: string;
  filename: string;
  stored_path: string;
  mime_type: string;
  file_size: number;
  sha256: string;
  status: string;
  page_count: number;
  chunk_count: number;
  error_message?: string | null;
  created_at: string;
}

export interface IndexRead {
  case_id: string;
  status: string;
  documents: DocumentRead[];
}

export interface ReadinessItem {
  key: string;
  label: string;
  status: 'READY' | 'UNAVAILABLE' | 'DENIED' | 'FAILED' | 'PENDING';
  message: string;
  remediation?: string | null;
}

export interface ReadinessReport {
  case_id: string;
  can_start: boolean;
  checks: Record<string, ReadinessItem>;
  blocking_reasons: string[];
}

export interface SessionRead {
  id: string;
  case_id: string;
  state: string;
  started_at?: string | null;
  paused_at?: string | null;
  ended_at?: string | null;
  last_fusion_snapshot?: any | null;
}
