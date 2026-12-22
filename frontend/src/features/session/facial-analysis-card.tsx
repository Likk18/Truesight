import React from 'react';
import { Camera, PauseCircle } from 'lucide-react';
import { StatusBadge } from '../../components/status-badge';

interface FacialAnalysisCardProps {
  sessionId?: string | null;
  state?: string;
  observation?: any;
}

export const FacialAnalysisCard: React.FC<FacialAnalysisCardProps> = ({
  sessionId,
  state = 'LIVE',
  observation,
}) => {
  const isLive = state === 'LIVE';
  const deception = observation?.deception;
  const emotion = observation?.emotion;
  const reasons: string[] = Array.isArray(deception?.reasons)
    ? deception.reasons.filter((r: string) => Boolean(r && r.trim()))
    : [];
  const formattedReasons = reasons.map((r) => {
    const trimmed = r.trim();
    const capitalized = trimmed.charAt(0).toUpperCase() + trimmed.slice(1);
    return /[.!?]$/.test(capitalized) ? capitalized : `${capitalized}.`;
  });
  const fps = observation?.fps;

  return (
    <section
      className="bg-card p-3.5 rounded-xl border border-border shadow-card flex flex-col shrink-0"
      aria-label="Facial Analysis"
    >
      <div className="flex items-center justify-between gap-2 mb-2">
        <h3 className="text-sm font-bold text-foreground flex items-center gap-2">
          <Camera className="w-4 h-4 text-primary" aria-hidden="true" />
          <span>Facial Analysis & Feed</span>
        </h3>
        <div className="flex items-center gap-2">
          {isLive && fps != null && fps > 0 && (
            <span className="text-[11px] font-mono text-muted-foreground tabular-nums">
              {Number(fps).toFixed(1)} FPS
            </span>
          )}
          <StatusBadge
            status={isLive ? 'LIVE' : 'PAUSED'}
            label={isLive ? 'Live' : 'Paused'}
          />
        </div>
      </div>

      <div className="w-full aspect-video max-h-[310px] bg-foreground rounded-lg flex items-center justify-center text-card relative overflow-hidden border border-border">
        {sessionId && isLive ? (
          <img
            src={`/api/sessions/${sessionId}/face/video-feed`}
            alt="Face Video Feed"
            className="w-full h-full object-cover"
          />
        ) : (
          <div className="text-center p-4 space-y-1.5 max-w-xs">
            <PauseCircle className="w-7 h-7 text-warning mx-auto" aria-hidden="true" />
            <p className="text-xs font-semibold text-card">
              Camera paused — last analysis values retained.
            </p>
            <p className="text-[11px] text-card/70">State: {state}</p>
          </div>
        )}
      </div>

      <div className="mt-2.5 grid grid-cols-3 gap-2">
        <div className="px-2.5 py-1.5 rounded-lg bg-background/70 border border-border/70">
          <span className="text-[10px] font-semibold text-muted-foreground uppercase block">
            AU Score
          </span>
          <span className="text-xs font-bold text-foreground tabular-nums">
            {observation?.au_score != null ? Number(observation.au_score).toFixed(3) : 'N/A'}
          </span>
        </div>
        <div className="px-2.5 py-1.5 rounded-lg bg-background/70 border border-border/70">
          <span className="text-[10px] font-semibold text-muted-foreground uppercase block">
            Expression
          </span>
          <span className="text-xs font-bold text-foreground truncate block">
            {emotion?.label || observation?.expression || 'Neutral'}
          </span>
        </div>
        <div className="px-2.5 py-1.5 rounded-lg bg-background/70 border border-border/70">
          <span className="text-[10px] font-semibold text-muted-foreground uppercase block">
            Signal
          </span>
          <span className="text-xs font-bold text-foreground truncate block">
            {deception?.label || observation?.verdict || (isLive ? 'Observing' : 'Retained')}
          </span>
        </div>
      </div>

      <div className="mt-2 min-h-[28px] flex items-center text-[11px] text-foreground/85 bg-background/60 px-2.5 py-1.5 rounded-lg border border-border/70">
        <span className="leading-snug line-clamp-2">
          {formattedReasons.length > 0
            ? formattedReasons.join(' ')
            : isLive
            ? 'Observing facial cues...'
            : 'Capture paused.'}
        </span>
      </div>
    </section>
  );
};
