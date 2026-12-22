import React, { useState, useEffect, useMemo, useRef } from 'react';
import { api } from '../lib/api';
import { SubjectRead, CaseRead, ReadinessReport } from '../types/api';
import { SubjectForm } from '../features/subjects/subject-form';
import { PdfUploader } from '../features/documents/pdf-uploader';
import { ReadinessCheckList } from '../components/readiness-check-list';
import { ConfirmationDialog } from '../components/confirmation-dialog';
import { StatusBadge } from '../components/status-badge';
import {
  Trash2,
  Play,
  AlertCircle,
  RefreshCw,
  Check,
  ChevronRight,
  ChevronLeft,
  FolderOpen,
  UserPlus,
  Search,
  FileText,
  X,
  Plus,
} from 'lucide-react';

interface CaseSetupPageProps {
  onStartAssessment: (sessionId: string) => void;
  newCaseTrigger?: number;
}

type Step = 1 | 2 | 3;

const STEPS: Array<{ id: Step; title: string; subtitle: string }> = [
  { id: 1, title: 'Subject & Case', subtitle: 'Pick existing or create new' },
  { id: 2, title: 'Evidence Corpus', subtitle: 'Upload & auto-index PDFs' },
  { id: 3, title: 'Readiness & Start', subtitle: 'Verify checks & launch' },
];

export const CaseSetupPage: React.FC<CaseSetupPageProps> = ({
  onStartAssessment,
  newCaseTrigger = 0,
}) => {
  const [step, setStep] = useState<Step>(1);
  const [subjects, setSubjects] = useState<SubjectRead[]>([]);
  const [cases, setCases] = useState<CaseRead[]>([]);
  const [selectedCaseId, setSelectedCaseId] = useState<string | null>(null);
  const [caseSearch, setCaseSearch] = useState('');
  const caseTitleInputRef = useRef<HTMLInputElement | null>(null);

  // New Case creation state
  const [newSubjectId, setNewSubjectId] = useState('');
  const [newCaseTitle, setNewCaseTitle] = useState('');
  const [showNewSubjectForm, setShowNewSubjectForm] = useState(false);
  const [creatingCase, setCreatingCase] = useState(false);

  // Readiness & Session state
  const [readiness, setReadiness] = useState<ReadinessReport | null>(null);
  const [loadingReadiness, setLoadingReadiness] = useState(false);
  const [starting, setStarting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [isDeleting, setIsDeleting] = useState(false);

  const loadData = async () => {
    try {
      const [sList, cList] = await Promise.all([api.listSubjects(), api.listCases()]);
      setSubjects(sList);
      setCases(cList);
      if (sList.length > 0 && !newSubjectId) {
        setNewSubjectId(sList[0].id);
      } else if (sList.length === 0) {
        setShowNewSubjectForm(true);
      }
      if (cList.length > 0 && !selectedCaseId) {
        setSelectedCaseId(cList[0].id);
      }
    } catch (err: any) {
      setError(err.message || 'Failed to load setup data');
    }
  };

  useEffect(() => {
    loadData();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const focusNewCase = () => {
    setStep(1);
    if (subjects.length === 0) {
      setShowNewSubjectForm(true);
    }
    setTimeout(() => {
      caseTitleInputRef.current?.focus();
    }, 50);
  };

  useEffect(() => {
    if (newCaseTrigger > 0) {
      focusNewCase();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [newCaseTrigger]);

  const loadReadiness = async (caseId: string) => {
    setLoadingReadiness(true);
    try {
      const rep = await api.getReadiness(caseId);
      setReadiness(rep);
    } catch (err: any) {
      setError(err.message || 'Failed to evaluate readiness');
    } finally {
      setLoadingReadiness(false);
    }
  };

  useEffect(() => {
    if (selectedCaseId) {
      loadReadiness(selectedCaseId);
    } else {
      setReadiness(null);
    }
  }, [selectedCaseId]);

  const filteredCases = useMemo(() => {
    const q = caseSearch.trim().toLowerCase();
    if (!q) return cases;
    return cases.filter(
      (c) =>
        c.title.toLowerCase().includes(q) ||
        (c.snapshot?.name || '').toLowerCase().includes(q)
    );
  }, [cases, caseSearch]);

  const activeCase = cases.find((c) => c.id === selectedCaseId) || null;
  const corpusReady = Boolean(readiness?.checks?.case_corpus?.status === 'READY');

  const handleCreateCase = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newSubjectId || !newCaseTitle.trim()) {
      setError('Select a subject and enter a case title.');
      return;
    }
    setCreatingCase(true);
    setError(null);
    try {
      const created = await api.createCase({
        subject_id: newSubjectId,
        title: newCaseTitle.trim(),
      });
      setNewCaseTitle('');
      setCases((prev) => [created, ...prev]);
      setSelectedCaseId(created.id);
      setStep(2);
    } catch (err: any) {
      setError(err.message || 'Failed to create case');
    } finally {
      setCreatingCase(false);
    }
  };

  const handleStart = async () => {
    if (!selectedCaseId) return;
    setError(null);
    setStarting(true);
    try {
      const session = await api.createSession(selectedCaseId);
      const started = await api.startSession(session.id);
      onStartAssessment(started.id);
    } catch (err: any) {
      setError(err.message || 'Failed to start session. Verify all readiness checks pass.');
    } finally {
      setStarting(false);
    }
  };

  const handleDeleteCase = async () => {
    if (!selectedCaseId) return;
    try {
      await api.deleteCase(selectedCaseId);
      setIsDeleting(false);
      const remaining = cases.filter((c) => c.id !== selectedCaseId);
      setCases(remaining);
      setSelectedCaseId(remaining[0]?.id || null);
      if (remaining.length === 0) setStep(1);
    } catch (err: any) {
      setError(err.message || 'Failed to delete case');
      setIsDeleting(false);
    }
  };

  const canGoToStep = (target: Step) => {
    if (target === 1) return true;
    return Boolean(selectedCaseId);
  };

  return (
    <div className="space-y-6">
      {/* Page Title */}
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-foreground tracking-tight">
            Case Setup & Readiness
          </h1>
          <p className="text-sm text-muted-foreground mt-1">
            Follow the three steps below to prepare your case and launch an assessment.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          {activeCase && (
            <div className="flex items-center gap-2 px-3.5 py-2 rounded-lg bg-card border border-border text-xs">
              <FolderOpen className="w-4 h-4 text-primary shrink-0" />
              <span className="font-bold text-foreground">{activeCase.title}</span>
              <span className="text-muted-foreground">({activeCase.snapshot?.name || 'Subject'})</span>
              <button
                type="button"
                onClick={() => setIsDeleting(true)}
                className="ml-2 p-1 text-muted-foreground hover:text-conflict rounded hover:bg-conflict/10 transition-colors"
                title="Delete active case"
                aria-label={`Delete case ${activeCase.title}`}
              >
                <Trash2 className="w-3.5 h-3.5" />
              </button>
            </div>
          )}
          <button
            type="button"
            onClick={focusNewCase}
            className="px-3.5 py-2 rounded-lg bg-foreground text-card text-xs font-semibold hover:bg-foreground/90 shadow-card inline-flex items-center gap-1.5 transition-colors"
          >
            <Plus className="w-3.5 h-3.5" />
            <span>New Case</span>
          </button>
        </div>
      </div>

      {/* Horizontal 3-Step Stepper */}
      <nav
        aria-label="Case Setup Steps"
        className="grid grid-cols-1 sm:grid-cols-3 gap-3 bg-card p-2 rounded-xl border border-border shadow-card"
      >
        {STEPS.map((s) => {
          const active = step === s.id;
          const completed =
            (s.id === 1 && Boolean(selectedCaseId) && step > 1) ||
            (s.id === 2 && corpusReady && step > 2);
          const reachable = canGoToStep(s.id);

          return (
            <button
              key={s.id}
              type="button"
              disabled={!reachable}
              onClick={() => reachable && setStep(s.id)}
              aria-current={active ? 'step' : undefined}
              className={`flex items-center gap-3 px-4 py-3 rounded-lg text-left transition-colors disabled:opacity-45 disabled:cursor-not-allowed ${
                active
                  ? 'bg-primary text-primary-foreground shadow-card'
                  : completed
                  ? 'bg-success/10 text-foreground hover:bg-success/15'
                  : 'hover:bg-surface-muted text-foreground'
              }`}
            >
              <span
                className={`w-7 h-7 rounded-full flex items-center justify-center text-xs font-extrabold shrink-0 border ${
                  active
                    ? 'bg-primary-foreground text-primary border-transparent'
                    : completed
                    ? 'bg-success text-primary-foreground border-transparent'
                    : 'bg-background text-muted-foreground border-border'
                }`}
              >
                {completed ? <Check className="w-4 h-4" /> : s.id}
              </span>
              <span className="min-w-0">
                <span className="text-sm font-bold block leading-tight truncate">{s.title}</span>
                <span
                  className={`text-[11px] block truncate mt-0.5 ${
                    active ? 'text-primary-foreground/85' : 'text-muted-foreground'
                  }`}
                >
                  {s.subtitle}
                </span>
              </span>
            </button>
          );
        })}
      </nav>

      {error && (
        <div
          role="alert"
          className="p-3.5 bg-conflict/10 border border-conflict/30 text-conflict text-sm rounded-xl flex items-center justify-between gap-3"
        >
          <div className="flex items-center gap-2.5">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
          <button
            type="button"
            onClick={() => setError(null)}
            className="p-1 hover:bg-conflict/10 rounded"
            aria-label="Dismiss error"
          >
            <X className="w-4 h-4" />
          </button>
        </div>
      )}

      {/* STEP 1: Subject & Case */}
      {step === 1 && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
          {/* Continue Existing Case */}
          <section className="lg:col-span-7 bg-card p-6 rounded-xl border border-border shadow-card space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="text-base font-bold text-foreground">Continue Existing Case</h2>
                <p className="text-xs text-muted-foreground mt-0.5">
                  Select a saved case to review its evidence or launch a session.
                </p>
              </div>
              <span className="text-xs font-mono text-muted-foreground tabular-nums">
                {cases.length} saved
              </span>
            </div>

            <div className="relative">
              <Search className="w-4 h-4 text-muted-foreground absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={caseSearch}
                onChange={(e) => setCaseSearch(e.target.value)}
                placeholder="Search by case title or subject..."
                className="w-full pl-9 pr-3 py-2 bg-background/60 border border-border rounded-lg text-sm text-foreground placeholder:text-muted-foreground/70"
              />
            </div>

            <div className="space-y-2 max-h-[380px] overflow-y-auto pr-1">
              {filteredCases.length === 0 ? (
                <div className="p-8 text-center text-xs text-muted-foreground border border-dashed border-border rounded-lg">
                  No matching cases found. Create a new case on the right.
                </div>
              ) : (
                filteredCases.map((c) => {
                  const selected = c.id === selectedCaseId;
                  return (
                    <button
                      key={c.id}
                      type="button"
                      onClick={() => setSelectedCaseId(c.id)}
                      className={`w-full text-left p-3.5 rounded-lg border transition-colors flex items-center justify-between gap-3 ${
                        selected
                          ? 'bg-primary/5 border-primary shadow-card'
                          : 'bg-background/40 border-border hover:bg-background'
                      }`}
                    >
                      <div className="min-w-0">
                        <p className="text-sm font-bold text-foreground truncate">{c.title}</p>
                        <p className="text-xs text-muted-foreground mt-0.5">
                          {c.snapshot?.name || 'Subject'} &bull;{' '}
                          {new Date(c.created_at).toLocaleDateString()}
                        </p>
                      </div>
                      <div className="flex items-center gap-2 shrink-0">
                        <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-surface-muted text-[11px] font-medium text-foreground tabular-nums">
                          <FileText className="w-3 h-3 text-evidence" />
                          {c.document_summary?.total ?? 0}
                        </span>
                        {selected && (
                          <span className="w-5 h-5 rounded-full bg-primary text-primary-foreground flex items-center justify-center">
                            <Check className="w-3 h-3" />
                          </span>
                        )}
                      </div>
                    </button>
                  );
                })
              )}
            </div>
          </section>

          {/* Start New Case (with inline + New Subject toggle) */}
          <section className="lg:col-span-5 bg-card p-6 rounded-xl border border-border shadow-card space-y-5">
            <div>
              <h2 className="text-base font-bold text-foreground">Start New Case</h2>
              <p className="text-xs text-muted-foreground mt-0.5">
                Link a reusable subject profile — a snapshot is locked into the case.
              </p>
            </div>

            <form onSubmit={handleCreateCase} className="space-y-4">
              <div>
                <div className="flex items-center justify-between mb-1.5">
                  <label
                    htmlFor="new-case-subject"
                    className="text-xs font-semibold text-foreground"
                  >
                    Subject *
                  </label>
                  <button
                    type="button"
                    onClick={() => setShowNewSubjectForm((v) => !v)}
                    className="text-xs font-semibold text-primary hover:underline inline-flex items-center gap-1"
                  >
                    <UserPlus className="w-3.5 h-3.5" />
                    <span>{showNewSubjectForm ? 'Close' : '+ New Subject'}</span>
                  </button>
                </div>
                <select
                  id="new-case-subject"
                  value={newSubjectId}
                  onChange={(e) => setNewSubjectId(e.target.value)}
                  className="w-full px-3 py-2 border border-border rounded-lg text-sm bg-background/60 text-foreground"
                >
                  {subjects.length === 0 && <option value="">Add a subject below first</option>}
                  {subjects.map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.name} {s.reference_label ? `(${s.reference_label})` : ''}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label
                  htmlFor="new-case-title"
                  className="block text-xs font-semibold text-foreground mb-1.5"
                >
                  Case Title *
                </label>
                <input
                  ref={caseTitleInputRef}
                  id="new-case-title"
                  type="text"
                  required
                  value={newCaseTitle}
                  onChange={(e) => setNewCaseTitle(e.target.value)}
                  placeholder="e.g. Interview 01 - Baseline Review"
                  className="w-full px-3 py-2 border border-border rounded-lg text-sm bg-background/60 text-foreground placeholder:text-muted-foreground/70"
                />
              </div>

              <button
                type="submit"
                disabled={creatingCase || subjects.length === 0 || !newCaseTitle.trim()}
                className="w-full px-4 py-2.5 bg-foreground text-card text-sm font-semibold rounded-lg shadow-card hover:bg-foreground/90 disabled:opacity-50 inline-flex items-center justify-center gap-2 transition-colors"
              >
                <span>{creatingCase ? 'Creating Case...' : 'Create Case & Add Evidence'}</span>
                <ChevronRight className="w-4 h-4" />
              </button>
            </form>

            {showNewSubjectForm && (
              <div className="pt-4 border-t border-border">
                <SubjectForm
                  onSubjectCreated={(sub) => {
                    setSubjects((prev) => [sub, ...prev]);
                    setNewSubjectId(sub.id);
                    setShowNewSubjectForm(false);
                  }}
                />
              </div>
            )}
          </section>
        </div>
      )}

      {/* STEP 2: Evidence Corpus */}
      {step === 2 && selectedCaseId && activeCase && (
        <div className="space-y-4">
          <PdfUploader
            caseId={selectedCaseId}
            onCorpusReady={() => loadReadiness(selectedCaseId)}
          />
        </div>
      )}

      {/* STEP 3: Readiness & Start */}
      {step === 3 && selectedCaseId && activeCase && (
        <div className="bg-card p-6 rounded-xl border border-border shadow-card space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-3 pb-4 border-b border-border">
            <div className="flex flex-wrap items-center gap-2.5">
              <span className="text-sm font-bold text-foreground">{activeCase.title}</span>
              <span className="text-xs text-muted-foreground">
                Subject: <strong className="text-foreground">{activeCase.snapshot?.name}</strong>
              </span>
              <StatusBadge
                status={readiness?.can_start ? 'READY' : 'UNAVAILABLE'}
                label={readiness?.can_start ? 'All Checks Passed' : 'Checks Incomplete'}
              />
            </div>

            <button
              type="button"
              onClick={() => loadReadiness(selectedCaseId)}
              disabled={loadingReadiness}
              className="px-3 py-1.5 text-xs font-semibold text-foreground bg-background border border-border rounded-lg hover:bg-surface-muted inline-flex items-center gap-1.5 transition-colors"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${loadingReadiness ? 'animate-spin' : ''}`} />
              <span>Re-check Readiness</span>
            </button>
          </div>

          <ReadinessCheckList report={readiness} loading={loadingReadiness} />
        </div>
      )}

      {/* Grounded Navigation Footer */}
      <div className="bg-card px-5 py-4 rounded-xl border border-border shadow-card flex flex-wrap items-center justify-between gap-3">
        <div>
          {step > 1 ? (
            <button
              type="button"
              onClick={() => setStep((step - 1) as Step)}
              className="px-4 py-2 text-sm font-semibold text-foreground bg-background border border-border rounded-lg hover:bg-surface-muted inline-flex items-center gap-1.5 transition-colors"
            >
              <ChevronLeft className="w-4 h-4" />
              <span>Back</span>
            </button>
          ) : (
            <span className="text-xs text-muted-foreground">
              {activeCase
                ? `Selected: ${activeCase.title}`
                : 'Select an existing case or create a new one.'}
            </span>
          )}
        </div>

        <div className="flex items-center gap-3">
          {step === 1 && (
            <button
              type="button"
              disabled={!selectedCaseId}
              onClick={() => setStep(2)}
              className="px-5 py-2.5 bg-primary text-primary-foreground text-sm font-semibold rounded-lg shadow-card hover:bg-primary/90 disabled:opacity-50 inline-flex items-center gap-1.5 transition-colors"
            >
              <span>Continue to Evidence</span>
              <ChevronRight className="w-4 h-4" />
            </button>
          )}

          {step === 2 && (
            <button
              type="button"
              onClick={() => {
                if (selectedCaseId) loadReadiness(selectedCaseId);
                setStep(3);
              }}
              className="px-5 py-2.5 bg-primary text-primary-foreground text-sm font-semibold rounded-lg shadow-card hover:bg-primary/90 inline-flex items-center gap-1.5 transition-colors"
            >
              <span>Continue to Readiness</span>
              <ChevronRight className="w-4 h-4" />
            </button>
          )}

          {step === 3 && (
            <button
              type="button"
              onClick={handleStart}
              disabled={!readiness?.can_start || starting}
              className="px-6 py-2.5 bg-success text-primary-foreground text-sm font-semibold rounded-lg shadow-card hover:bg-success/90 disabled:opacity-50 disabled:cursor-not-allowed inline-flex items-center gap-2 transition-colors"
            >
              <Play className="w-4 h-4 fill-current" />
              <span>{starting ? 'Starting Session...' : 'Start Session'}</span>
            </button>
          )}
        </div>
      </div>

      <ConfirmationDialog
        isOpen={isDeleting}
        title={`Delete Case "${activeCase?.title || ''}"?`}
        description="Deleting this case will permanently cascade and delete all uploaded PDFs, index data, sessions, transcript sentences, fusion snapshots, and generated reports for this case. Reusable subject profiles are preserved."
        confirmLabel="Delete Case & Dependent Data"
        variant="danger"
        onConfirm={handleDeleteCase}
        onCancel={() => setIsDeleting(false)}
      />
    </div>
  );
};
