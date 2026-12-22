import React from 'react';
import { MessageSquare } from 'lucide-react';
import { StatusBadge } from '../../components/status-badge';

interface SentenceEntry {
  id?: string;
  sequence: number;
  text: string;
  timestamp: number;
  evidence_status?: string;
}

interface CurrentTranscriptProps {
  transcript: string;
  transcriptTimestamp?: number | null;
  processingState?: string;
  finalSentences?: SentenceEntry[];
  evidenceStatusMap?: Record<string, string>;
  latestEvidenceStatus?: string | null;
}

function toneForStatus(rawStatus?: string | null): string {
  const s = (rawStatus || '').toUpperCase();
  if (s === 'SUPPORTED' || s === 'CONSISTENT') {
    return 'bg-success/10 border-success/40 text-success';
  }
  if (s === 'CONTRADICTED' || s === 'DECEPTIVE') {
    return 'bg-conflict/10 border-conflict/40 text-conflict';
  }
  return 'bg-surface-muted/60 border-border text-muted-foreground';
}

export const CurrentTranscript: React.FC<CurrentTranscriptProps> = ({
  transcript,
  transcriptTimestamp,
  processingState = 'LISTENING',
  finalSentences = [],
  evidenceStatusMap = {},
  latestEvidenceStatus = null,
}) => {
  const liveBoxTone = transcript
    ? toneForStatus(latestEvidenceStatus)
    : 'bg-background/80 border-border text-foreground';

  return (
    <section
      className="bg-card p-3.5 rounded-xl border border-border shadow-card flex flex-col flex-1 min-h-0"
      aria-label="Current Transcript"
    >
      <div className="flex items-center justify-between gap-2 mb-2 shrink-0">
        <h3 className="text-sm font-bold text-foreground flex items-center gap-2">
          <MessageSquare className="w-4 h-4 text-primary" aria-hidden="true" />
          <span>Current Transcript</span>
        </h3>
        <div className="flex items-center gap-2">
          {transcriptTimestamp != null && (
            <span className="text-[11px] font-mono text-muted-foreground tabular-nums">
              {transcriptTimestamp.toFixed(1)}s
            </span>
          )}
          <StatusBadge status={processingState} />
        </div>
      </div>

      <div
        className={`px-3 py-2 rounded-lg border min-h-[46px] text-xs font-medium leading-relaxed mb-2 shrink-0 transition-colors ${liveBoxTone}`}
      >
        {transcript || (
          <span className="text-muted-foreground italic font-normal">
            Listening for finalized speech sentence...
          </span>
        )}
      </div>

      <div className="flex items-center justify-between mb-1 shrink-0">
        <h4 className="text-[10px] font-bold text-muted-foreground uppercase tracking-wider">
          Finalized Sentences
        </h4>
        <div className="flex items-center gap-2 text-[10px] text-muted-foreground">
          <span className="inline-flex items-center gap-1">
            <span className="w-2 h-2 rounded-full bg-success" aria-hidden="true" />
            Consistent
          </span>
          <span className="inline-flex items-center gap-1">
            <span className="w-2 h-2 rounded-full bg-conflict" aria-hidden="true" />
            Inconsistent
          </span>
          <span className="tabular-nums font-semibold">({finalSentences.length})</span>
        </div>
      </div>

      <div className="space-y-1.5 overflow-y-auto pr-1 flex-1 min-h-0">
        {finalSentences.length === 0 ? (
          <p className="text-[11px] text-muted-foreground">No finalized sentences yet.</p>
        ) : (
          [...finalSentences]
            .sort((a, b) => (b.sequence ?? 0) - (a.sequence ?? 0))
            .map((s) => {
            const normKey = (s.text || '').trim().toLowerCase();
            const resolvedStatus =
              (s.id && evidenceStatusMap[s.id]) ||
              evidenceStatusMap[normKey] ||
              s.evidence_status ||
              'PENDING';
            const rowTone = toneForStatus(resolvedStatus);

            return (
              <div
                key={s.id || s.sequence}
                className={`text-[11px] border px-2.5 py-1.5 rounded-md flex items-start justify-between gap-2 transition-colors ${rowTone}`}
              >
                <span className="leading-snug font-medium">{s.text}</span>
                <span className="opacity-75 font-mono tabular-nums shrink-0">
                  #{s.sequence}
                </span>
              </div>
            );
          })
        )}
      </div>
    </section>
  );
};
