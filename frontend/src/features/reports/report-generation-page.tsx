import React, { useEffect, useRef, useState } from 'react';
import { api } from '../../lib/api';
import { RefreshCw, AlertCircle, RotateCcw } from 'lucide-react';
import { StatusBadge } from '../../components/status-badge';

interface ReportGenerationPageProps {
  sessionId: string;
  onReportReady: (reportId: string) => void;
}

export const ReportGenerationPage: React.FC<ReportGenerationPageProps> = ({
  sessionId,
  onReportReady,
}) => {
  const [status, setStatus] = useState<string>('FINALIZING');
  const [error, setError] = useState<string | null>(null);
  const [retrying, setRetrying] = useState(false);
  const onReportReadyRef = useRef(onReportReady);
  const startedForSessionRef = useRef<string | null>(null);

  useEffect(() => {
    onReportReadyRef.current = onReportReady;
  }, [onReportReady]);

  const runFinalize = async () => {
    setError(null);
    setStatus('FINALIZING');
    setRetrying(true);
    try {
      const res = await api.endSession(sessionId);
      if (res && res.id) {
        setStatus('COMPLETED');
        onReportReadyRef.current(res.id);
      } else {
        setStatus('FAILED');
        setError('Report finalization returned no report ID.');
      }
    } catch (err: any) {
      setStatus('FAILED');
      setError(err?.message || 'Error finalizing report.');
    } finally {
      setRetrying(false);
    }
  };

  useEffect(() => {
    if (startedForSessionRef.current === sessionId) return;
    startedForSessionRef.current = sessionId;
    runFinalize();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sessionId]);

  return (
    <div className="max-w-lg mx-auto mt-14 bg-card p-8 rounded-xl border border-border shadow-card text-center space-y-6">
      <div
        className={`w-16 h-16 rounded-full flex items-center justify-center mx-auto shadow-card ${
          status === 'FAILED'
            ? 'bg-conflict text-primary-foreground'
            : 'bg-primary text-primary-foreground'
        }`}
      >
        {status === 'FAILED' ? (
          <AlertCircle className="w-8 h-8" aria-hidden="true" />
        ) : (
          <RefreshCw className="w-8 h-8 animate-spin" aria-hidden="true" />
        )}
      </div>

      <div className="space-y-2">
        <StatusBadge status={status} />
        <h2 className="text-xl font-extrabold text-foreground tracking-tight">
          {status === 'FAILED'
            ? 'Report Finalization Failed'
            : 'Finalizing Assessment & Report'}
        </h2>
        <p className="text-sm text-muted-foreground leading-relaxed">
          {status === 'FAILED'
            ? 'Could not finalize the report snapshot. Review the error below and retry.'
            : 'Stopping active workers, compiling chronological transcript sentences, and generating immutable PDF and JSON export artifacts.'}
        </p>
      </div>

      {error && (
        <div
          role="alert"
          className="p-3.5 bg-conflict/10 border border-conflict/30 text-conflict text-xs rounded-lg text-left"
        >
          {error}
        </div>
      )}

      {status === 'FAILED' && (
        <button
          type="button"
          onClick={runFinalize}
          disabled={retrying}
          className="px-5 py-2.5 bg-primary text-primary-foreground text-sm font-semibold rounded-lg shadow-card hover:bg-primary/90 disabled:opacity-50 inline-flex items-center gap-2 transition-colors"
        >
          <RotateCcw className="w-4 h-4" />
          <span>{retrying ? 'Retrying...' : 'Retry Report Generation'}</span>
        </button>
      )}
    </div>
  );
};
