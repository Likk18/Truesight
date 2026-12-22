import React, { useState, useEffect } from 'react';
import { api } from '../lib/api';
import { ReportSnapshotSchema } from '../types/reports';
import { ReportReview } from '../features/reports/report-review';
import { ArrowLeft } from 'lucide-react';

interface ReportReviewPageProps {
  reportId: string;
  onBack: () => void;
}

export const ReportReviewPage: React.FC<ReportReviewPageProps> = ({ reportId, onBack }) => {
  const [snapshot, setSnapshot] = useState<ReportSnapshotSchema | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const load = async () => {
      try {
        const rep = await api.getReport(reportId);
        if (rep.payload_json) {
          setSnapshot(JSON.parse(rep.payload_json));
        } else {
          setSnapshot({
            report_id: rep.id,
            case_id: rep.case_id,
            case_title: 'Assessment Case',
            subject: { name: 'Subject' },
            session_id: 'session-id',
            session_completed_at: rep.created_at,
            timeline: [],
            transcript: [],
            face_findings: [],
            voice_findings: [],
            warnings: [],
          });
        }
      } catch (err: any) {
        setError(err.message || 'Failed to load report payload');
      } finally {
        setLoading(false);
      }
    };
    load();
  }, [reportId]);

  const handleRetryExport = async (format: string) => {
    try {
      await api.retryExport(reportId, format);
    } catch (err: any) {
      setError(err.message || 'Failed to retry export');
    }
  };

  if (loading) {
    return <div className="text-sm text-muted-foreground p-8 text-center">Loading report review...</div>;
  }

  if (error || !snapshot) {
    return (
      <div className="space-y-4">
        <button
          type="button"
          onClick={onBack}
          className="text-xs font-semibold text-muted-foreground hover:text-foreground inline-flex items-center gap-1"
        >
          <ArrowLeft className="w-4 h-4" />
          <span>Back to Evidence & Reports</span>
        </button>
        <div className="p-4 bg-conflict/10 border border-conflict/30 text-conflict text-sm rounded-xl">
          {error || 'Report not found'}
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-5">
      <div>
        <button
          type="button"
          onClick={onBack}
          className="text-xs font-semibold text-muted-foreground hover:text-foreground inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-card border border-border transition-colors"
        >
          <ArrowLeft className="w-4 h-4" />
          <span>Back to Evidence & Reports</span>
        </button>
      </div>

      <ReportReview reportId={reportId} snapshot={snapshot} onRetryExport={handleRetryExport} />
    </div>
  );
};
