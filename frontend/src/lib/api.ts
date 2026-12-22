import {
  SubjectRead,
  SubjectCreate,
  SubjectUpdate,
  CaseRead,
  CaseCreate,
  DocumentRead,
  IndexRead,
  ReadinessReport,
  SessionRead,
} from '../types/api';
import { ReportRead } from '../types/reports';

async function handleResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    let errorDetail = response.statusText;
    try {
      const errJson = await response.json();
      errorDetail = errJson.detail || errJson.message || JSON.stringify(errJson);
    } catch {
      // ignore
    }
    throw new Error(`API Error (${response.status}): ${errorDetail}`);
  }
  if (response.status === 204) {
    return {} as T;
  }
  return response.json();
}

export const api = {
  // Subjects
  async listSubjects(): Promise<SubjectRead[]> {
    const res = await fetch('/api/subjects');
    return handleResponse<SubjectRead[]>(res);
  },
  async createSubject(payload: SubjectCreate): Promise<SubjectRead> {
    const res = await fetch('/api/subjects', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    return handleResponse<SubjectRead>(res);
  },
  async updateSubject(id: string, payload: SubjectUpdate): Promise<SubjectRead> {
    const res = await fetch(`/api/subjects/${id}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    return handleResponse<SubjectRead>(res);
  },
  async deleteSubject(id: string): Promise<void> {
    const res = await fetch(`/api/subjects/${id}`, { method: 'DELETE' });
    return handleResponse<void>(res);
  },

  // Cases
  async listCases(): Promise<CaseRead[]> {
    const res = await fetch('/api/cases');
    return handleResponse<CaseRead[]>(res);
  },
  async createCase(payload: CaseCreate): Promise<CaseRead> {
    const res = await fetch('/api/cases', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    return handleResponse<CaseRead>(res);
  },
  async getCase(caseId: string): Promise<CaseRead> {
    const res = await fetch(`/api/cases/${caseId}`);
    return handleResponse<CaseRead>(res);
  },
  async deleteCase(caseId: string): Promise<void> {
    const res = await fetch(`/api/cases/${caseId}`, { method: 'DELETE' });
    return handleResponse<void>(res);
  },

  // Documents & Index
  async uploadDocuments(caseId: string, files: File[]): Promise<DocumentRead[]> {
    const formData = new FormData();
    files.forEach((file) => formData.append('files', file));
    const res = await fetch(`/api/cases/${caseId}/documents`, {
      method: 'POST',
      body: formData,
    });
    return handleResponse<DocumentRead[]>(res);
  },
  async listDocuments(caseId: string): Promise<DocumentRead[]> {
    const res = await fetch(`/api/cases/${caseId}/documents`);
    return handleResponse<DocumentRead[]>(res);
  },
  async deleteDocument(documentId: string): Promise<void> {
    const res = await fetch(`/api/documents/${documentId}`, { method: 'DELETE' });
    return handleResponse<void>(res);
  },
  async startIndex(caseId: string): Promise<IndexRead> {
    const res = await fetch(`/api/cases/${caseId}/index`, { method: 'POST' });
    return handleResponse<IndexRead>(res);
  },
  async getIndexStatus(caseId: string): Promise<IndexRead> {
    const res = await fetch(`/api/cases/${caseId}/index`);
    return handleResponse<IndexRead>(res);
  },

  // Readiness
  async getReadiness(caseId: string): Promise<ReadinessReport> {
    const res = await fetch(`/api/cases/${caseId}/readiness`);
    return handleResponse<ReadinessReport>(res);
  },
  async evaluateReadiness(caseId: string): Promise<ReadinessReport> {
    const res = await fetch(`/api/cases/${caseId}/readiness`, { method: 'POST' });
    return handleResponse<ReadinessReport>(res);
  },

  // Sessions
  async createSession(caseId: string): Promise<SessionRead> {
    const res = await fetch(`/api/cases/${caseId}/sessions`, { method: 'POST' });
    return handleResponse<SessionRead>(res);
  },
  async startSession(sessionId: string): Promise<SessionRead> {
    const res = await fetch(`/api/sessions/${sessionId}/start`, { method: 'POST' });
    return handleResponse<SessionRead>(res);
  },
  async pauseSession(sessionId: string): Promise<SessionRead> {
    const res = await fetch(`/api/sessions/${sessionId}/pause`, { method: 'POST' });
    return handleResponse<SessionRead>(res);
  },
  async resumeSession(sessionId: string): Promise<SessionRead> {
    const res = await fetch(`/api/sessions/${sessionId}/resume`, { method: 'POST' });
    return handleResponse<SessionRead>(res);
  },
  async endSession(sessionId: string): Promise<ReportRead> {
    const res = await fetch(`/api/sessions/${sessionId}/end`, { method: 'POST' });
    return handleResponse<ReportRead>(res);
  },
  async getSession(sessionId: string): Promise<SessionRead> {
    const res = await fetch(`/api/sessions/${sessionId}`);
    return handleResponse<SessionRead>(res);
  },
  async getActiveSession(): Promise<SessionRead> {
    const res = await fetch('/api/sessions/active');
    return handleResponse<SessionRead>(res);
  },

  // Reports
  async listReports(): Promise<ReportRead[]> {
    const res = await fetch('/api/reports');
    return handleResponse<ReportRead[]>(res);
  },
  async getReport(reportId: string): Promise<ReportRead> {
    const res = await fetch(`/api/reports/${reportId}`);
    return handleResponse<ReportRead>(res);
  },
  async getReportStatus(reportId: string): Promise<any> {
    const res = await fetch(`/api/reports/${reportId}/status`);
    return handleResponse<any>(res);
  },
  async retryExport(reportId: string, format: string): Promise<ReportRead> {
    const res = await fetch(`/api/reports/${reportId}/export/${format}/retry`, { method: 'POST' });
    return handleResponse<ReportRead>(res);
  },

  // System & Analytics
  async getSystemHealth(): Promise<any> {
    const res = await fetch('/api/system/health');
    return handleResponse<any>(res);
  },
  async getSystemReadiness(): Promise<any> {
    const res = await fetch('/api/system/readiness');
    return handleResponse<any>(res);
  },
};
