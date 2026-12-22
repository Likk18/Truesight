import React from 'react';
import { ShieldCheck } from 'lucide-react';
import { StatusBadge } from '../status-badge';

interface ModalitySignal {
  signal?: string | null;
  score?: number | null;
  confidence?: number | null;
  status?: string;
}

interface FusionMeterProps {
  fusionIndex?: number | null;
  displayState?: string;
  agreement?: { status?: string; consensus?: string; summary?: string } | any;
  rationale?: string;
  modalitySignals?: Record<string, ModalitySignal>;
  evidenceInconsistencyIndex?: number | null;
}

function fmtPct(val?: number | null): string {
  if (val === null || val === undefined || Number.isNaN(Number(val))) return '--';
  const n = Number(val);
  const norm = n > 1 ? n / 100 : n;
  return `${Math.min(100, Math.max(0, Math.round(norm * 100)))}%`;
}

export const FusionMeter: React.FC<FusionMeterProps> = ({
  fusionIndex,
  displayState = 'UNAVAILABLE',
  agreement,
  modalitySignals = {},
  evidenceInconsistencyIndex = null,
}) => {
  const percentage =
    fusionIndex != null
      ? Math.min(100, Math.max(0, Math.round((fusionIndex > 1 ? fusionIndex / 100 : fusionIndex) * 100)))
      : null;

  const stateUpper = (displayState || '').toUpperCase();
  const isTruthful =
    stateUpper === 'TRUTHFUL' ||
    (percentage != null && percentage >= 50 && stateUpper !== 'DECEPTIVE');
  const isDeceptive =
    stateUpper === 'DECEPTIVE' || (percentage != null && percentage < 50);

  const heroBg = isTruthful
    ? 'bg-success/10 border-success/25'
    : isDeceptive
    ? 'bg-conflict/10 border-conflict/25'
    : 'bg-background/70 border-border';
  const scoreColor = isTruthful
    ? 'text-success'
    : isDeceptive
    ? 'text-conflict'
    : 'text-foreground';
  const barTone = isTruthful ? 'bg-success' : isDeceptive ? 'bg-conflict' : 'bg-primary';

  const effectiveEvidenceScore =
    evidenceInconsistencyIndex != null
      ? evidenceInconsistencyIndex
      : modalitySignals.evidence?.score;

  const tiles = [
    {
      key: 'face',
      label: 'Face',
      score: modalitySignals.face?.score,
      cardTone: 'bg-primary/10 border-primary/25',
      valueTone: 'text-primary',
    },
    {
      key: 'voice',
      label: 'Voice',
      score: modalitySignals.voice?.score,
      cardTone: 'bg-voice/10 border-voice/25',
      valueTone: 'text-voice',
    },
    {
      key: 'evidence',
      label: 'Evidence',
      score: effectiveEvidenceScore,
      cardTone: 'bg-evidence/10 border-evidence/25',
      valueTone: 'text-evidence',
    },
  ];

  return (
    <section
      className={`p-3.5 rounded-xl border shadow-card h-full flex flex-col justify-between gap-2.5 transition-colors ${heroBg}`}
      aria-label="Truth Verification Score Hero"
    >
      {/* Card Header */}
      <div className="flex items-center justify-between gap-2 shrink-0">
        <h2 className="text-sm font-bold text-foreground flex items-center gap-2">
          <ShieldCheck className="w-4 h-4 text-primary" aria-hidden="true" />
          <span>Truth Verification Score</span>
        </h2>
        <StatusBadge status={displayState} />
      </div>

      {/* Centered Big Score */}
      <div className="text-center flex-1 flex flex-col items-center justify-center py-1">
        <span className={`text-5xl font-extrabold tabular-nums tracking-tight leading-none block ${scoreColor}`}>
          {percentage != null ? `${percentage}%` : '--'}
        </span>
        <span className="text-[11px] font-extrabold uppercase tracking-widest text-foreground/80 mt-1.5 block">
          {displayState}
        </span>
      </div>

      {/* Horizontal Threshold Meter */}
      <div className="shrink-0">
        <div className="flex items-center justify-between text-[10px] font-bold uppercase tracking-wider mb-1">
          <span className="text-conflict">Deceptive (0–49%)</span>
          <span className="text-muted-foreground">50%</span>
          <span className="text-success">Truthful (50–100%)</span>
        </div>
        <div
          className="relative w-full h-2.5 bg-card rounded-full overflow-hidden border border-border/80"
          role="progressbar"
          aria-valuenow={percentage ?? 0}
          aria-valuemin={0}
          aria-valuemax={100}
          aria-label="Truth Verification Score meter"
        >
          <div className="absolute inset-y-0 left-1/2 w-0.5 bg-foreground/40 z-10" aria-hidden="true" />
          <div
            className={`h-full transition-all duration-300 rounded-full ${barTone}`}
            style={{ width: `${percentage ?? 0}%` }}
          />
        </div>
        {(agreement?.status || agreement?.consensus) && (
          <div className="text-[10px] text-muted-foreground mt-1">
            Modality Agreement:{' '}
            <strong className="text-foreground">{agreement.status || agreement.consensus}</strong>
          </div>
        )}
      </div>

      {/* Compact Colored Modality Tiles */}
      <div className="grid grid-cols-3 gap-2 shrink-0">
        {tiles.map(({ key, label, score, cardTone, valueTone }) => (
          <div
            key={key}
            className={`rounded-lg border flex flex-col items-center justify-center text-center px-2 py-2 ${cardTone}`}
          >
            <span className="text-[10px] font-bold uppercase tracking-wider text-muted-foreground leading-none">
              {label}
            </span>
            <span className={`text-lg font-extrabold tabular-nums leading-tight mt-1 ${valueTone}`}>
              {fmtPct(score)}
            </span>
          </div>
        ))}
      </div>
    </section>
  );
};
