import React from 'react';
import { ReportSnapshotSchema } from '../../types/reports';
import { StatusBadge } from '../../components/status-badge';
import {
  Download,
  AlertTriangle,
  User,
  Calendar,
  Clock,
  RefreshCw,
  Sparkles,
  HelpCircle,
  CheckCircle2,
} from 'lucide-react';

interface ReportReviewProps {
  reportId: string;
  snapshot: ReportSnapshotSchema;
  onRetryExport?: (format: string) => void;
}

function formatEventLabel(eventType: string): string {
  const key = (eventType || '').replace('SESSION_', '').toUpperCase();
  const labels: Record<string, string> = {
    STARTING: 'Session Starting',
    LIVE: 'Session Live',
    PAUSED: 'Session Paused',
    RESUMED: 'Session Resumed',
    DISCONNECTED: 'Disconnected',
    COMPLETED: 'Session Completed',
    FAILED: 'Session Failed',
    VOICE_OBSERVATION: 'Voice Analysis',
    FACE_OBSERVATION: 'Facial Analysis',
    TRANSCRIPT_FINALIZED: 'Transcript Sentence',
    EVIDENCE_FINDING: 'Evidence Finding',
    WORKER_ERROR: 'Worker Error',
  };
  return labels[key] || key.replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase());
}

function formatEventDetail(eventType: string, payload?: string | null): string {
  const key = (eventType || '').replace('SESSION_', '').toUpperCase();
  const raw = (payload || '').trim();
  if (!raw) {
    const defaults: Record<string, string> = {
      STARTING: 'Initializing camera, voice, and evidence workers.',
      LIVE: 'Live multimodal capture started.',
      PAUSED: 'Capture paused.',
      RESUMED: 'Capture resumed.',
      DISCONNECTED: 'Connection lost; capture paused automatically.',
      COMPLETED: 'Assessment finalized and report saved.',
    };
    return defaults[key] || '—';
  }
  if (raw.startsWith('{')) {
    try {
      const p = JSON.parse(raw);
      if (key === 'VOICE_OBSERVATION') {
        const verdict = p.verdict || 'Analyzed';
        const score = p.score != null ? `, score ${Number(p.score).toFixed(2)}` : '';
        const quality = p.quality_status ? `, quality ${p.quality_status}` : '';
        return `${verdict} (${score.replace(/^, /, '')}${quality})`.replace('()', '').trim();
      }
      if (key === 'TRANSCRIPT_FINALIZED') {
        const seq = p.sequence != null ? `#${p.sequence}: ` : '';
        const text = p.text ? `"${p.text}"` : 'Empty sentence';
        return `Sentence ${seq}${text}`;
      }
      if (key === 'EVIDENCE_FINDING') {
        const label = p.mapped_class_label || p.status || 'Evaluated';
        const stmt = p.statement ? ` for "${p.statement}"` : '';
        return `${label}${stmt}`;
      }
      if (key === 'FACE_OBSERVATION') {
        const expr = p.expression || 'Neutral';
        const verdict = p.verdict || 'Observing';
        return `${verdict} — expression ${expr}`;
      }
      return p.message || p.description || p.summary || p.reason || formatEventLabel(eventType);
    } catch {
      return formatEventLabel(eventType);
    }
  }
  return raw;
}

export const ReportReview: React.FC<ReportReviewProps> = ({
  reportId,
  snapshot,
  onRetryExport,
}) => {
  const ai = snapshot.ai_summary;

  return (
    <div className="space-y-8 bg-card p-6 lg:p-8 rounded-xl border border-border shadow-card">
      {/* Executive Dossier Header */}
      <div className="flex flex-col md:flex-row md:items-start md:justify-between pb-6 border-b border-border gap-4">
        <div>
          <div className="flex flex-wrap items-center gap-2.5">
            <h1 className="text-2xl font-extrabold text-foreground tracking-tight">
              Assessment Report
            </h1>
            <StatusBadge status="COMPLETED" label="Finalized Snapshot" />
          </div>
          <p className="text-sm text-muted-foreground mt-1.5">
            Case: <strong className="text-foreground">{snapshot.case_title}</strong> &bull; Report{' '}
            <span className="font-mono text-xs">{reportId.slice(0, 12)}</span>
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <a
            href={`/api/reports/${reportId}/export/json`}
            download
            className="px-4 py-2 text-sm font-semibold text-foreground bg-background border border-border rounded-lg hover:bg-surface-muted inline-flex items-center gap-2 transition-colors"
          >
            <Download className="w-4 h-4 text-muted-foreground" />
            <span>Export JSON</span>
          </a>
          <a
            href={`/api/reports/${reportId}/export/pdf`}
            download
            className="px-4 py-2 text-sm font-semibold text-primary-foreground bg-primary rounded-lg hover:bg-primary/90 inline-flex items-center gap-2 shadow-card transition-colors"
          >
            <Download className="w-4 h-4" />
            <span>Export PDF</span>
          </a>
          {onRetryExport && (
            <button
              type="button"
              onClick={() => onRetryExport('pdf')}
              className="px-3 py-2 text-xs font-semibold text-muted-foreground hover:text-foreground border border-border rounded-lg inline-flex items-center gap-1.5"
              title="Regenerate PDF export"
            >
              <RefreshCw className="w-3.5 h-3.5" />
              <span>Retry Export</span>
            </button>
          )}
        </div>
      </div>

      {/* Subject & Session Metadata */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6 bg-background/70 p-5 rounded-xl border border-border">
        <div>
          <h3 className="text-xs font-bold text-muted-foreground uppercase tracking-wider mb-2.5 flex items-center gap-1.5">
            <User className="w-4 h-4 text-primary" />
            <span>Subject Snapshot</span>
          </h3>
          <div className="space-y-1 text-sm">
            <p className="font-bold text-foreground">{snapshot.subject?.name}</p>
            {snapshot.subject?.age && (
              <p className="text-muted-foreground tabular-nums">Age: {snapshot.subject.age}</p>
            )}
            {snapshot.subject?.reference_label && (
              <p className="text-muted-foreground">Reference: {snapshot.subject.reference_label}</p>
            )}
            {snapshot.subject?.context && (
              <p className="text-muted-foreground">Context: {snapshot.subject.context}</p>
            )}
          </div>
        </div>

        <div>
          <h3 className="text-xs font-bold text-muted-foreground uppercase tracking-wider mb-2.5 flex items-center gap-1.5">
            <Calendar className="w-4 h-4 text-primary" />
            <span>Session Metadata</span>
          </h3>
          <div className="space-y-1 text-sm text-muted-foreground">
            <p>
              Session ID:{' '}
              <span className="font-mono text-xs text-foreground">{snapshot.session_id}</span>
            </p>
            <p>
              Completed At:{' '}
              <span className="text-foreground">
                {new Date(snapshot.session_completed_at).toLocaleString()}
              </span>
            </p>
            <p className="tabular-nums">
              Sentences: <strong className="text-foreground">{snapshot.transcript?.length || 0}</strong>{' '}
              &bull; Face Obs: <strong className="text-foreground">{snapshot.face_findings?.length || 0}</strong>{' '}
              &bull; Voice Obs: <strong className="text-foreground">{snapshot.voice_findings?.length || 0}</strong>
            </p>
          </div>
        </div>
      </div>

      {/* AI Executive Summary */}
      {ai && ai.executive_summary && (
        <section className="p-6 bg-background/80 rounded-xl border border-border space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-base font-bold text-foreground flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-primary" />
              <span>AI Executive Summary</span>
            </h2>
            {ai.generated_by && (
              <span className="text-[11px] font-mono text-muted-foreground px-2 py-0.5 rounded bg-card border border-border">
                {ai.generated_by}
              </span>
            )}
          </div>

          <p className="text-sm text-foreground leading-relaxed whitespace-pre-line">
            {ai.executive_summary}
          </p>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-5 pt-3 border-t border-border">
            {ai.key_observations && ai.key_observations.length > 0 && (
              <div className="space-y-2">
                <h3 className="text-xs font-bold text-muted-foreground uppercase tracking-wider flex items-center gap-1.5">
                  <CheckCircle2 className="w-3.5 h-3.5 text-success" />
                  <span>Key Observations</span>
                </h3>
                <ul className="space-y-1.5 text-xs text-foreground list-disc list-inside leading-relaxed">
                  {ai.key_observations.map((obs, idx) => (
                    <li key={idx}>{obs}</li>
                  ))}
                </ul>
              </div>
            )}

            {ai.follow_up_questions && ai.follow_up_questions.length > 0 && (
              <div className="space-y-2">
                <h3 className="text-xs font-bold text-muted-foreground uppercase tracking-wider flex items-center gap-1.5">
                  <HelpCircle className="w-3.5 h-3.5 text-voice" />
                  <span>Suggested Follow-Up Inquiries</span>
                </h3>
                <ul className="space-y-1.5 text-xs text-foreground list-disc list-inside leading-relaxed">
                  {ai.follow_up_questions.map((q, idx) => (
                    <li key={idx}>{q}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        </section>
      )}

      {/* Chronological Transcript & Evidence */}
      <div className="space-y-4">
        <h2 className="text-base font-bold text-foreground">
          Chronological Transcript & Evidence Verification
        </h2>
        {snapshot.transcript && snapshot.transcript.length > 0 ? (
          <div className="space-y-3">
            {snapshot.transcript.map((item) => (
              <div
                key={item.id}
                className="p-4 bg-background/50 border border-border rounded-xl space-y-2.5"
              >
                <div className="flex items-center justify-between text-xs text-muted-foreground">
                  <span className="font-bold text-foreground">Sentence #{item.sequence}</span>
                  <span className="inline-flex items-center font-mono tabular-nums">
                    <Clock className="w-3.5 h-3.5 mr-1" />
                    {item.timestamp.toFixed(1)}s
                  </span>
                </div>
                <p className="text-sm text-foreground font-medium leading-relaxed">"{item.text}"</p>
                <div className="flex flex-wrap items-center gap-2 pt-2 border-t border-border/70">
                  <StatusBadge status={item.evidence_status} />
                  {item.evidence && (
                    <span className="text-xs text-muted-foreground">
                      Mapped Label:{' '}
                      <strong className="text-foreground">{item.evidence.mapped_class_label}</strong>{' '}
                      &bull; Sufficiency: {item.evidence.evidence_sufficiency}
                    </span>
                  )}
                </div>
                {item.evidence && item.evidence.excerpts && item.evidence.excerpts.length > 0 && (
                  <div className="mt-2 p-3 bg-card rounded-lg border border-border text-xs text-foreground space-y-1">
                    <span className="font-bold text-evidence uppercase tracking-wider text-[11px]">
                      Source Excerpt
                    </span>
                    <p className="italic leading-relaxed">
                      "{item.evidence.excerpts[0].chunk_text}"
                    </p>
                    <span className="text-muted-foreground block">
                      Page {item.evidence.excerpts[0].page_number}
                    </span>
                  </div>
                )}
              </div>
            ))}
          </div>
        ) : (
          <p className="text-sm text-muted-foreground italic">
            No transcript sentences recorded for this session.
          </p>
        )}
      </div>

      {/* Session Timeline */}
      {snapshot.timeline && snapshot.timeline.length > 0 && (
        <div className="space-y-3">
          <h2 className="text-base font-bold text-foreground">Session Timeline</h2>
          <div className="overflow-x-auto rounded-xl border border-border">
            <table className="min-w-full divide-y divide-border text-xs">
              <thead className="bg-background/80">
                <tr>
                  <th className="px-3 py-2 text-left font-semibold text-muted-foreground uppercase">
                    Time
                  </th>
                  <th className="px-3 py-2 text-left font-semibold text-muted-foreground uppercase">
                    Event
                  </th>
                  <th className="px-3 py-2 text-left font-semibold text-muted-foreground uppercase">
                    Detail
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border bg-card">
                {snapshot.timeline.slice(0, 25).map((ev, i) => (
                  <tr key={i}>
                    <td className="px-3 py-2 font-mono text-muted-foreground whitespace-nowrap tabular-nums">
                      {new Date(ev.timestamp).toLocaleTimeString()}
                    </td>
                    <td className="px-3 py-2 font-semibold text-foreground whitespace-nowrap">
                      {formatEventLabel(ev.event_type)}
                    </td>
                    <td className="px-3 py-2 text-foreground/85 max-w-md">
                      {formatEventDetail(ev.event_type, ev.payload)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Warnings */}
      {snapshot.warnings && snapshot.warnings.length > 0 && (
        <div className="p-4 bg-warning/10 border border-warning/30 rounded-xl text-xs text-foreground space-y-1.5">
          <div className="font-bold flex items-center gap-1.5 text-warning">
            <AlertTriangle className="w-4 h-4" />
            <span>Session Warnings</span>
          </div>
          <ul className="list-disc list-inside space-y-0.5 text-muted-foreground">
            {snapshot.warnings.map((w, idx) => (
              <li key={idx}>{w}</li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
};
