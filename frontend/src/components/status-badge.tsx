import React from 'react';
import { CheckCircle2, XCircle, AlertTriangle, Clock } from 'lucide-react';

interface StatusBadgeProps {
  status: string;
  label?: string;
}

export const StatusBadge: React.FC<StatusBadgeProps> = ({ status, label }) => {
  const upper = (status || '').toUpperCase();

  let tone = 'bg-surface-muted text-muted-foreground border-border';
  let Icon: React.ComponentType<{ className?: string }> | null = null;

  if (['TRUTHFUL', 'READY', 'INDEXED', 'COMPLETED', 'SUPPORTED', 'SUCCESS', 'CONFIGURED', 'AVAILABLE'].includes(upper)) {
    tone = 'bg-success/10 text-success border-success/30';
    Icon = CheckCircle2;
  } else if (['DECEPTIVE', 'UNAVAILABLE', 'FAILED', 'DENIED', 'CONTRADICTED', 'CONFLICTED', 'MISSING', 'MISSING_KEY'].includes(upper)) {
    tone = 'bg-conflict/10 text-conflict border-conflict/30';
    Icon = XCircle;
  } else if (['INDEXING', 'PENDING', 'STARTING', 'LIVE', 'MIXED', 'PAUSED', 'DEGRADED', 'DISCONNECTED'].includes(upper)) {
    tone = 'bg-warning/10 text-warning border-warning/30';
    Icon = upper === 'MIXED' || upper === 'DEGRADED' ? AlertTriangle : Clock;
  }

  return (
    <span className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-semibold border ${tone}`}>
      {Icon && <Icon className="w-3.5 h-3.5 shrink-0" aria-hidden="true" />}
      <span>{label || status}</span>
    </span>
  );
};
