import React, { useState, useEffect } from 'react';
import { api } from '../../lib/api';
import { SubjectRead, CaseRead } from '../../types/api';
import { FolderPlus } from 'lucide-react';

interface CasePickerProps {
  subjects: SubjectRead[];
  cases: CaseRead[];
  onCaseCreated: (newCase: CaseRead) => void;
  onSelectCase: (caseId: string) => void;
  selectedCaseId: string | null;
}

export const CasePicker: React.FC<CasePickerProps> = ({
  subjects,
  cases,
  onCaseCreated,
  onSelectCase,
  selectedCaseId,
}) => {
  const [subjectId, setSubjectId] = useState(subjects[0]?.id || '');
  const [title, setTitle] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (subjects.length === 0) {
      setSubjectId('');
      return;
    }
    const stillExists = subjects.some((s) => s.id === subjectId);
    if (!subjectId || !stillExists) {
      setSubjectId(subjects[0].id);
    }
  }, [subjects, subjectId]);

  const handleCreateCase = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!subjectId || !title.trim()) {
      setError('Subject and case title are required.');
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const c = await api.createCase({ subject_id: subjectId, title: title.trim() });
      setTitle('');
      onCaseCreated(c);
      onSelectCase(c.id);
    } catch (err: any) {
      setError(err.message || 'Failed to create case');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="bg-card p-6 rounded-xl border border-border shadow-card space-y-5">
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h3 className="text-base font-bold text-foreground flex items-center gap-2">
            <FolderPlus className="w-4 h-4 text-primary" aria-hidden="true" />
            <span>Select or Create Case</span>
          </h3>
          <p className="text-xs text-muted-foreground mt-0.5">
            Each case snapshots the selected subject profile for historical integrity.
          </p>
        </div>
        <div className="w-full md:w-72">
          <label htmlFor="active-case-select" className="block text-xs font-semibold text-foreground mb-1">
            Active Case
          </label>
          <select
            id="active-case-select"
            value={selectedCaseId || ''}
            onChange={(e) => onSelectCase(e.target.value)}
            className="w-full px-3 py-2 border border-border rounded-lg text-sm bg-background/60 text-foreground"
          >
            <option value="">-- Select a Case --</option>
            {cases.map((c) => (
              <option key={c.id} value={c.id}>
                {c.title} ({c.snapshot?.name || 'Subject'})
              </option>
            ))}
          </select>
        </div>
      </div>

      <hr className="border-border" />

      <form onSubmit={handleCreateCase} className="space-y-4">
        <h4 className="text-sm font-bold text-foreground">New Case for Subject</h4>
        {error && (
          <div className="p-3 bg-conflict/10 border border-conflict/30 text-conflict text-xs rounded-lg font-medium">
            {error}
          </div>
        )}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label htmlFor="case-subject-select" className="block text-xs font-semibold text-foreground mb-1.5">
              Subject *
            </label>
            <select
              id="case-subject-select"
              value={subjectId}
              onChange={(e) => setSubjectId(e.target.value)}
              className="w-full px-3 py-2 border border-border rounded-lg text-sm bg-background/60 text-foreground"
            >
              {subjects.length === 0 && <option value="">Create a subject first</option>}
              {subjects.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.name} {s.reference_label ? `(${s.reference_label})` : ''}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label htmlFor="case-title-input" className="block text-xs font-semibold text-foreground mb-1.5">
              Case Title *
            </label>
            <input
              id="case-title-input"
              type="text"
              required
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="e.g. Interview 01 - Financial Discrepancy"
              className="w-full px-3 py-2 border border-border rounded-lg text-sm bg-background/60 text-foreground placeholder:text-muted-foreground/70"
            />
          </div>
        </div>
        <div className="flex justify-end pt-1">
          <button
            type="submit"
            disabled={loading || subjects.length === 0}
            className="px-4 py-2 bg-foreground text-card text-sm font-semibold rounded-lg shadow-card hover:bg-foreground/90 disabled:opacity-50 transition-colors"
          >
            {loading ? 'Creating...' : 'Create Case'}
          </button>
        </div>
      </form>
    </div>
  );
};
