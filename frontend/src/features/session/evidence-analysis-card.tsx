import React from 'react';
import { FileText } from 'lucide-react';
import { StatusBadge } from '../../components/status-badge';

export interface ActiveEvidenceFinding {
  sentence: string;
  citation: string;
  status: string;
  explanation: string;
  mappedLabel?: string;
  sufficiency?: string;
  inconsistencyIndex?: number | null;
}

interface EvidenceAnalysisCardProps {
  currentFinding?: ActiveEvidenceFinding | null;
  analyzingSentence?: string | null;
  isAnalyzing?: boolean;
  /** Legacy array prop kept optional for compatibility */
  findings?: ActiveEvidenceFinding[];
}

function sanitizeExplanation(raw?: string): string {
  if (!raw) return 'Awaiting evidence cross-reference.';
  if (raw.includes('429') || raw.includes('RESOURCE_EXHAUSTED') || raw.includes('rate_limit')) {
    return 'Provider temporarily rate-limited — falling back automatically on next statement.';
  }
  return raw;
}

export const EvidenceAnalysisCard: React.FC<EvidenceAnalysisCardProps> = ({
  currentFinding,
  analyzingSentence,
  isAnalyzing = false,
  findings = [],
}) => {
  const active = currentFinding ?? (findings.length > 0 ? findings[0] : null);
  const statusUpper = (active?.status || '').toUpperCase();
  const labelLower = (active?.mappedLabel || '').toLowerCase();

  const isConsistent =
    !isAnalyzing &&
    (statusUpper === 'SUPPORTED' || labelLower.includes('consistent'));
  const isInconsistent =
    !isAnalyzing &&
    (statusUpper === 'CONTRADICTED' ||
      labelLower.includes('high inconsistency') ||
      labelLower.includes('moderate inconsistency'));

  const sentenceBoxTone = isConsistent
    ? 'bg-success/10 border-success/40 text-success'
    : isInconsistent
    ? 'bg-conflict/10 border-conflict/40 text-conflict'
    : isAnalyzing
    ? 'bg-warning/10 border-warning/40 text-foreground'
    : 'bg-background/70 border-border text-foreground';

  const displaySentence = isAnalyzing
    ? analyzingSentence || active?.sentence
    : active?.sentence || analyzingSentence;

  const incIndex = active?.inconsistencyIndex;
  const incPct =
    incIndex != null
      ? Math.min(100, Math.max(0, Math.round((incIndex > 1 ? incIndex / 100 : incIndex) * 100)))
      : null;

  return (
    <section
      className="bg-card p-3.5 rounded-xl border border-border shadow-card flex flex-col h-full min-h-0"
      aria-label="Evidence Analysis"
    >
      <div className="flex items-center justify-between gap-2 mb-2 shrink-0">
        <h3 className="text-sm font-bold text-foreground flex items-center gap-2">
          <FileText className="w-4 h-4 text-evidence" aria-hidden="true" />
          <span>Evidence Analysis</span>
        </h3>
        <StatusBadge
          status={isAnalyzing ? 'INDEXING' : active?.status || 'PENDING'}
          label={isAnalyzing ? 'Analyzing' : active?.status || 'Awaiting'}
        />
      </div>

      {!displaySentence && !active ? (
        <div className="flex-1 flex items-center justify-center text-xs text-muted-foreground italic text-center px-3">
          Awaiting a finalized spoken statement to analyze against indexed case documents...
        </div>
      ) : (
        <div className="flex flex-col gap-2 flex-1 min-h-0">
          {/* 1. Color-coded Current Analyzed Transcript */}
          <div className={`px-3 py-2 rounded-lg border transition-colors shrink-0 ${sentenceBoxTone}`}>
            <span className="text-[10px] font-bold uppercase tracking-wider opacity-80 block mb-0.5">
              Current Transcript Analyzed
            </span>
            <p className="text-xs font-bold leading-snug line-clamp-2">
              "{displaySentence || '—'}"
            </p>
          </div>

          {/* 2. Features Being Analyzed + Inconsistency Index */}
          <div className="grid grid-cols-12 gap-2 flex-1 min-h-0 items-stretch">
            <div className="col-span-8 flex flex-col justify-between gap-1.5 min-w-0 bg-background/60 border border-border rounded-lg p-2.5">
              <div className="grid grid-cols-2 gap-2 text-[11px]">
                <div className="min-w-0">
                  <span className="text-[9px] font-bold uppercase text-muted-foreground block">
                    Feature / Verdict
                  </span>
                  <span className="font-semibold text-foreground truncate block">
                    {active?.mappedLabel || (isAnalyzing ? 'Retrieving...' : '—')}
                  </span>
                </div>
                <div className="min-w-0">
                  <span className="text-[9px] font-bold uppercase text-muted-foreground block">
                    Sufficiency / Ref
                  </span>
                  <span className="font-semibold text-foreground truncate block">
                    {active?.sufficiency || active?.citation || (isAnalyzing ? 'Matching' : '—')}
                  </span>
                </div>
              </div>
              <p className="text-[11px] text-muted-foreground leading-snug line-clamp-2">
                {sanitizeExplanation(active?.explanation)}
              </p>
            </div>

            {/* Prominent Inconsistency Index */}
            <div
              className={`col-span-4 rounded-lg border p-2.5 flex flex-col items-center justify-center text-center gap-1.5 ${
                isInconsistent
                  ? 'bg-conflict/10 border-conflict/30'
                  : isConsistent
                  ? 'bg-success/10 border-success/30'
                  : 'bg-background/70 border-border'
              }`}
            >
              <span className="text-[9px] font-bold uppercase tracking-wider text-muted-foreground leading-tight">
                Inconsistency
                <br />
                Index
              </span>
              <span
                className={`text-2xl font-extrabold tabular-nums leading-none ${
                  isInconsistent
                    ? 'text-conflict'
                    : isConsistent
                    ? 'text-success'
                    : 'text-foreground'
                }`}
              >
                {incPct != null ? `${incPct}%` : '--'}
              </span>
              <div className="w-full h-1.5 bg-surface-muted rounded-full overflow-hidden border border-border/60">
                <div
                  className={`h-full rounded-full transition-all duration-300 ${
                    isInconsistent ? 'bg-conflict' : isConsistent ? 'bg-success' : 'bg-evidence'
                  }`}
                  style={{ width: `${incPct ?? 0}%` }}
                />
              </div>
            </div>
          </div>
        </div>
      )}
    </section>
  );
};
