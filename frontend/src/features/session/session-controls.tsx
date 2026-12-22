import React from 'react';
import { Play, Pause, Square } from 'lucide-react';
import { StatusBadge } from '../../components/status-badge';

interface SessionControlsProps {
  state: string;
  onStart: () => void;
  onPause: () => void;
  onResume: () => void;
  onEnd: () => void;
  loading?: boolean;
}

export const SessionControls: React.FC<SessionControlsProps> = ({
  state,
  onStart,
  onPause,
  onResume,
  onEnd,
  loading = false,
}) => {
  return (
    <div className="flex flex-wrap items-center gap-3 bg-card p-3 rounded-xl border border-border shadow-card">
      <div className="flex items-center gap-2 pr-2 border-r border-border">
        <span className="text-xs font-semibold text-muted-foreground uppercase tracking-wide">
          Session
        </span>
        <StatusBadge status={state} />
      </div>

      {(state === 'CREATED' || state === 'READY' || state === 'PREPARING') && (
        <button
          type="button"
          onClick={onStart}
          disabled={loading}
          className="px-3.5 py-2 bg-success text-primary-foreground text-xs font-semibold rounded-lg hover:bg-success/90 disabled:opacity-50 flex items-center gap-1.5 transition-colors shadow-card"
        >
          <Play className="w-3.5 h-3.5 fill-current" />
          <span>Start</span>
        </button>
      )}

      {state === 'LIVE' && (
        <button
          type="button"
          onClick={onPause}
          disabled={loading}
          className="px-3.5 py-2 bg-warning text-primary-foreground text-xs font-semibold rounded-lg hover:bg-warning/90 disabled:opacity-50 flex items-center gap-1.5 transition-colors shadow-card"
        >
          <Pause className="w-3.5 h-3.5 fill-current" />
          <span>Pause</span>
        </button>
      )}

      {(state === 'PAUSED' || state === 'DISCONNECTED') && (
        <button
          type="button"
          onClick={onResume}
          disabled={loading}
          className="px-3.5 py-2 bg-voice text-primary-foreground text-xs font-semibold rounded-lg hover:bg-voice/90 disabled:opacity-50 flex items-center gap-1.5 transition-colors shadow-card"
        >
          <Play className="w-3.5 h-3.5 fill-current" />
          <span>Resume</span>
        </button>
      )}

      {['LIVE', 'PAUSED', 'DISCONNECTED'].includes(state) && (
        <button
          type="button"
          onClick={onEnd}
          disabled={loading}
          className="px-3.5 py-2 bg-conflict text-primary-foreground text-xs font-semibold rounded-lg hover:bg-conflict/90 disabled:opacity-50 flex items-center gap-1.5 transition-colors shadow-card"
        >
          <Square className="w-3.5 h-3.5 fill-current" />
          <span>End Session</span>
        </button>
      )}
    </div>
  );
};
