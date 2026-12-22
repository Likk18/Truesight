import React, { useState, useEffect } from 'react';
import { api } from '../lib/api';
import { ReportRead } from '../types/reports';
import { CaseRead, SubjectRead } from '../types/api';
import { StatusBadge } from '../components/status-badge';
import { ConfirmationDialog } from '../components/confirmation-dialog';
import { FileText, Download, Trash2, Calendar, FolderOpen, Users } from 'lucide-react';

interface EvidenceReportsPageProps {
  onSelectReport: (reportId: string) => void;
}

export const EvidenceReportsPage: React.FC<EvidenceReportsPageProps> = ({ onSelectReport }) => {
  const [reports, setReports] = useState<ReportRead[]>([]);
  const [cases, setCases] = useState<CaseRead[]>([]);
  const [subjects, setSubjects] = useState<SubjectRead[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<{
    kind: 'case' | 'subject';
    id: string;
    name: string;
  } | null>(null);

  const loadAll = async () => {
    setLoading(true);
    setError(null);
    try {
      const [repList, caseList, subList] = await Promise.all([
        api.listReports(),
        api.listCases(),
        api.listSubjects(),
      ]);
      setReports(repList);
      setCases(caseList);
      setSubjects(subList);
    } catch (err: any) {
      setError(err.message || 'Failed to load reports and case archive');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const handleConfirmDelete = async () => {
    if (!deleteTarget) return;
    try {
      if (deleteTarget.kind === 'case') {
        await api.deleteCase(deleteTarget.id);
      } else {
        await api.deleteSubject(deleteTarget.id);
      }
      setDeleteTarget(null);
      await loadAll();
    } catch (err: any) {
      setError(err.message || 'Failed to delete record');
      setDeleteTarget(null);
    }
  };

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-extrabold text-foreground tracking-tight">
          Evidence & Reports
        </h1>
        <p className="text-sm text-muted-foreground mt-1">
          Review immutable finalized assessment reports, export PDF/JSON snapshots, and manage stored
          cases and subjects.
        </p>
      </div>

      {error && (
        <div className="p-3.5 bg-conflict/10 border border-conflict/30 text-conflict text-xs rounded-xl font-medium">
          {error}
        </div>
      )}

      {/* Finalized Reports */}
      <section className="space-y-3" aria-label="Finalized Reports">
        <h2 className="text-base font-bold text-foreground">Finalized Session Reports</h2>
        {loading ? (
          <div className="text-sm text-muted-foreground py-4">Loading reports...</div>
        ) : reports.length === 0 ? (
          <div className="bg-card p-10 rounded-xl border border-border text-center space-y-2 shadow-card">
            <FileText className="w-10 h-10 text-muted-foreground/50 mx-auto" />
            <h3 className="text-sm font-bold text-foreground">No finalized reports found</h3>
            <p className="text-xs text-muted-foreground">
              Complete an assessment session to generate an immutable report snapshot.
            </p>
          </div>
        ) : (
          <div className="bg-card rounded-xl border border-border shadow-card divide-y divide-border overflow-hidden">
            {reports.map((rep) => (
              <div
                key={rep.id}
                className="p-4 flex flex-wrap items-center justify-between gap-4 hover:bg-background/50 transition-colors"
              >
                <div className="flex items-center gap-3.5 min-w-0">
                  <div className="w-10 h-10 rounded-lg bg-primary/10 text-primary flex items-center justify-center shrink-0">
                    <FileText className="w-5 h-5" />
                  </div>
                  <div className="min-w-0">
                    <button
                      type="button"
                      onClick={() => onSelectReport(rep.id)}
                      className="text-sm font-bold text-foreground hover:text-primary transition-colors text-left"
                    >
                      Report #{rep.id.substring(0, 8)}
                    </button>
                    <p className="text-xs text-muted-foreground flex items-center gap-1.5 mt-0.5">
                      <Calendar className="w-3.5 h-3.5" />
                      <span>{new Date(rep.created_at).toLocaleString()}</span>
                      <span>&bull;</span>
                      <span className="font-mono">Case {rep.case_id.substring(0, 8)}</span>
                    </p>
                  </div>
                </div>

                <div className="flex items-center gap-2.5">
                  <StatusBadge status="COMPLETED" label="Finalized" />
                  <a
                    href={`/api/reports/${rep.id}/export/pdf`}
                    download
                    className="p-2 text-muted-foreground hover:text-foreground bg-background border border-border rounded-lg hover:bg-surface-muted transition-colors"
                    title="Download PDF"
                    aria-label={`Download PDF for report ${rep.id.substring(0, 8)}`}
                  >
                    <Download className="w-4 h-4" />
                  </a>
                  <button
                    type="button"
                    onClick={() => onSelectReport(rep.id)}
                    className="px-3.5 py-1.5 text-xs font-semibold text-primary-foreground bg-primary rounded-lg hover:bg-primary/90 transition-colors shadow-card"
                  >
                    Review
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      {/* Case & Subject Inventory */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <section className="bg-card p-5 rounded-xl border border-border shadow-card space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-bold text-foreground flex items-center gap-2">
              <FolderOpen className="w-4 h-4 text-evidence" />
              <span>Cases ({cases.length})</span>
            </h2>
          </div>
          {cases.length === 0 ? (
            <p className="text-xs text-muted-foreground">No cases created yet.</p>
          ) : (
            <div className="divide-y divide-border border border-border rounded-lg overflow-hidden">
              {cases.map((c) => (
                <div key={c.id} className="p-3 flex items-center justify-between gap-3 bg-card">
                  <div className="min-w-0">
                    <p className="text-sm font-semibold text-foreground truncate">{c.title}</p>
                    <p className="text-xs text-muted-foreground">
                      Subject: {c.snapshot?.name || 'Unknown'} &bull;{' '}
                      {new Date(c.created_at).toLocaleDateString()}
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => setDeleteTarget({ kind: 'case', id: c.id, name: c.title })}
                    className="p-1.5 text-muted-foreground hover:text-conflict rounded-md hover:bg-conflict/10 transition-colors shrink-0"
                    title="Delete case"
                    aria-label={`Delete case ${c.title}`}
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              ))}
            </div>
          )}
        </section>

        <section className="bg-card p-5 rounded-xl border border-border shadow-card space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-bold text-foreground flex items-center gap-2">
              <Users className="w-4 h-4 text-primary" />
              <span>Reusable Subjects ({subjects.length})</span>
            </h2>
          </div>
          {subjects.length === 0 ? (
            <p className="text-xs text-muted-foreground">No subject profiles saved yet.</p>
          ) : (
            <div className="divide-y divide-border border border-border rounded-lg overflow-hidden">
              {subjects.map((s) => (
                <div key={s.id} className="p-3 flex items-center justify-between gap-3 bg-card">
                  <div className="min-w-0">
                    <p className="text-sm font-semibold text-foreground truncate">{s.name}</p>
                    <p className="text-xs text-muted-foreground">
                      {s.reference_label || 'No Ref'} {s.context ? `• ${s.context}` : ''}
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => setDeleteTarget({ kind: 'subject', id: s.id, name: s.name })}
                    className="p-1.5 text-muted-foreground hover:text-conflict rounded-md hover:bg-conflict/10 transition-colors shrink-0"
                    title="Delete subject"
                    aria-label={`Delete subject ${s.name}`}
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              ))}
            </div>
          )}
        </section>
      </div>

      <ConfirmationDialog
        isOpen={Boolean(deleteTarget)}
        title={
          deleteTarget?.kind === 'case'
            ? `Delete Case "${deleteTarget.name}"?`
            : `Delete Subject "${deleteTarget?.name || ''}"?`
        }
        description={
          deleteTarget?.kind === 'case'
            ? 'This will permanently delete the case and cascade to all dependent PDFs, index data, sessions, transcript sentences, fusion snapshots, and reports.'
            : 'This will remove the reusable subject profile. Existing case snapshots remain intact.'
        }
        confirmLabel="Confirm Delete"
        variant="danger"
        onConfirm={handleConfirmDelete}
        onCancel={() => setDeleteTarget(null)}
      />
    </div>
  );
};
