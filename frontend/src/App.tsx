import React, { useState, useEffect } from 'react';
import { AppShell } from './components/app-shell';
import { CaseSetupPage } from './pages/case-setup-page';
import { AssessmentPage } from './pages/assessment-page';
import { EvidenceReportsPage } from './pages/evidence-reports-page';
import { ReportReviewPage } from './pages/report-review-page';
import { ReportGenerationPage } from './features/reports/report-generation-page';
import { SystemAnalyticsPage } from './pages/system-analytics-page';
import { api } from './lib/api';

export function App() {
  const [currentTab, setCurrentTab] = useState<'setup' | 'assessment' | 'reports' | 'analytics'>('setup');
  const [activeSessionId, setActiveSessionId] = useState<string | null>(null);
  const [generatingSessionId, setGeneratingSessionId] = useState<string | null>(null);
  const [selectedReportId, setSelectedReportId] = useState<string | null>(null);
  const [newCaseTrigger, setNewCaseTrigger] = useState(0);

  useEffect(() => {
    api
      .getActiveSession()
      .then((sess) => {
        if (sess && sess.id) {
          setActiveSessionId(sess.id);
        }
      })
      .catch(() => {
        // No active session
      });
  }, []);

  const handleTabChange = (tab: 'setup' | 'assessment' | 'reports' | 'analytics') => {
    setCurrentTab(tab);
    if (tab !== 'reports') {
      setSelectedReportId(null);
    }
  };

  const handleNewCase = () => {
    setSelectedReportId(null);
    setGeneratingSessionId(null);
    setCurrentTab('setup');
    setNewCaseTrigger((n) => n + 1);
  };

  return (
    <AppShell currentTab={currentTab} onTabChange={handleTabChange} onNewCase={handleNewCase}>
      {currentTab === 'setup' && (
        <CaseSetupPage
          newCaseTrigger={newCaseTrigger}
          onStartAssessment={(sessionId) => {
            setActiveSessionId(sessionId);
            setCurrentTab('assessment');
          }}
        />
      )}

      {currentTab === 'assessment' && !generatingSessionId && (
        <AssessmentPage
          sessionId={activeSessionId}
          onEndSession={(sessionId) => {
            setGeneratingSessionId(sessionId);
          }}
        />
      )}

      {currentTab === 'assessment' && generatingSessionId && (
        <ReportGenerationPage
          sessionId={generatingSessionId}
          onReportReady={(reportId) => {
            setGeneratingSessionId(null);
            setActiveSessionId(null);
            setSelectedReportId(reportId);
            setCurrentTab('reports');
          }}
        />
      )}

      {currentTab === 'reports' && !selectedReportId && (
        <EvidenceReportsPage
          onSelectReport={(reportId) => setSelectedReportId(reportId)}
        />
      )}

      {currentTab === 'reports' && selectedReportId && (
        <ReportReviewPage
          reportId={selectedReportId}
          onBack={() => setSelectedReportId(null)}
        />
      )}

      {currentTab === 'analytics' && <SystemAnalyticsPage />}
    </AppShell>
  );
}

export default App;
