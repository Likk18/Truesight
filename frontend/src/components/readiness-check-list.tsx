import React from 'react';
import { ReadinessReport } from '../types/api';
import { StatusBadge } from './status-badge';
import { CheckCircle2, XCircle, AlertTriangle } from 'lucide-react';

interface ReadinessCheckListProps {
  report: ReadinessReport | null;
  loading: boolean;
}

export const ReadinessCheckList: React.FC<ReadinessCheckListProps> = ({ report, loading }) => {
  if (loading) {
    return <div className="text-sm text-muted-foreground py-4">Evaluating readiness checks...</div>;
  }

  if (!report || !report.checks) {
    return <div className="text-sm text-muted-foreground py-4">No readiness evaluation available.</div>;
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-border">
        <div>
          <h4 className="font-bold text-foreground">Modality & System Readiness</h4>
          <p className="text-xs text-muted-foreground">All required checks must pass before session start.</p>
        </div>
        <StatusBadge
          status={report.can_start ? 'READY' : 'UNAVAILABLE'}
          label={report.can_start ? 'Ready to Start' : 'Action Required'}
        />
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
        {Object.entries(report.checks).map(([key, check]) => {
          const isReady = check.status === 'READY';
          return (
            <div
              key={key}
              className={`p-3.5 rounded-lg border flex items-start gap-3 ${
                isReady ? 'bg-success/5 border-success/30' : 'bg-conflict/5 border-conflict/30'
              }`}
            >
              <div className="mt-0.5 shrink-0">
                {isReady ? (
                  <CheckCircle2 className="w-5 h-5 text-success" aria-hidden="true" />
                ) : (
                  <XCircle className="w-5 h-5 text-conflict" aria-hidden="true" />
                )}
              </div>
              <div className="flex-1 min-w-0">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-sm font-semibold text-foreground truncate">{check.label}</span>
                  <StatusBadge status={check.status} />
                </div>
                <p className="text-xs text-muted-foreground mt-1 leading-relaxed">{check.message}</p>
                {check.remediation && (
                  <p className="text-xs text-conflict font-medium mt-1.5">
                    Action: {check.remediation}
                  </p>
                )}
              </div>
            </div>
          );
        })}
      </div>

      {report.blocking_reasons && report.blocking_reasons.length > 0 && (
        <div className="p-3.5 bg-warning/10 border border-warning/30 rounded-lg text-xs text-foreground space-y-1">
          <div className="font-bold flex items-center gap-1.5 text-warning">
            <AlertTriangle className="w-4 h-4" aria-hidden="true" />
            <span>Blocking Reasons</span>
          </div>
          <ul className="list-disc list-inside space-y-0.5 text-muted-foreground">
            {report.blocking_reasons.map((reason, idx) => (
              <li key={idx}>{reason}</li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
};
