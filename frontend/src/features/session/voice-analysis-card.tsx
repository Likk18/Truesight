import React from 'react';
import { Mic } from 'lucide-react';
import { StatusBadge } from '../../components/status-badge';

interface VoiceAnalysisCardProps {
  observation?: any;
}

export const VoiceAnalysisCard: React.FC<VoiceAnalysisCardProps> = ({ observation }) => {
  const verdict = observation?.verdict || 'Awaiting';
  const quality = observation?.quality_status || 'PENDING';
  const score = observation?.score != null ? Number(observation.score) : null;
  const scorePct = score != null ? Math.min(100, Math.max(0, Math.round((score > 1 ? score / 100 : score) * 100))) : 0;
  const confidence = observation?.confidence != null ? Number(observation.confidence) : null;

  const isDeceptive = String(verdict).toLowerCase().includes('decept');
  const isTruthful = String(verdict).toLowerCase().includes('truth');
  const indicatorTone = isDeceptive
    ? 'bg-conflict/10 border-conflict/30 text-conflict'
    : isTruthful
    ? 'bg-success/10 border-success/30 text-success'
    : 'bg-background/70 border-border text-foreground';

  const qualityGood = String(quality).toUpperCase() === 'GOOD' || String(quality).toUpperCase() === 'READY';
  const qualityTone = qualityGood
    ? 'bg-success/10 border-success/30 text-success'
    : 'bg-background/70 border-border text-foreground';

  return (
    <section
      className="bg-card p-3.5 rounded-xl border border-border shadow-card flex flex-col h-full min-h-0"
      aria-label="Voice Analysis"
    >
      <div className="flex items-center justify-between gap-2 mb-2.5 shrink-0">
        <h3 className="text-sm font-bold text-foreground flex items-center gap-2">
          <Mic className="w-4 h-4 text-voice" aria-hidden="true" />
          <span>Voice Analysis</span>
        </h3>
        <StatusBadge status={quality} label={quality === 'PENDING' ? 'Awaiting' : quality} />
      </div>

      {/* 3 Large Full-Height Metric Tiles */}
      <div className="grid grid-cols-3 gap-2.5 flex-1 min-h-0 items-stretch">
        {/* Indicator */}
        <div
          className={`rounded-xl border p-3 flex flex-col items-center justify-center text-center gap-1.5 min-w-0 ${indicatorTone}`}
        >
          <span className="text-[10px] font-bold uppercase tracking-wider text-muted-foreground">
            Indicator
          </span>
          <span className="text-xl xl:text-2xl font-extrabold tracking-tight leading-tight truncate max-w-full">
            {verdict}
          </span>
          <span className="text-[10px] text-muted-foreground tabular-nums">
            {confidence != null ? `Conf ${Math.round(confidence * 100)}%` : 'Acoustic cue'}
          </span>
        </div>

        {/* Score */}
        <div className="rounded-xl border border-border bg-background/70 p-3 flex flex-col items-center justify-center text-center gap-2 min-w-0">
          <span className="text-[10px] font-bold uppercase tracking-wider text-muted-foreground">
            Score
          </span>
          <span className="text-2xl xl:text-3xl font-extrabold text-voice tabular-nums tracking-tight leading-none">
            {score != null ? score.toFixed(2) : '--'}
          </span>
          <div className="w-full h-1.5 bg-surface-muted rounded-full overflow-hidden border border-border/60">
            <div
              className="h-full bg-voice rounded-full transition-all duration-300"
              style={{ width: `${score != null ? scorePct : 0}%` }}
            />
          </div>
        </div>

        {/* Quality */}
        <div
          className={`rounded-xl border p-3 flex flex-col items-center justify-center text-center gap-1.5 min-w-0 ${qualityTone}`}
        >
          <span className="text-[10px] font-bold uppercase tracking-wider text-muted-foreground">
            Quality
          </span>
          <span className="text-xl xl:text-2xl font-extrabold tracking-tight leading-tight truncate max-w-full">
            {quality === 'PENDING' ? 'Normal' : quality}
          </span>
          <span className="text-[10px] text-muted-foreground">
            {observation?.speech_detected === false ? 'Low signal' : 'Capture stream'}
          </span>
        </div>
      </div>
    </section>
  );
};
