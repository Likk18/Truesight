import React, { useState, useEffect, useCallback } from 'react';
import { useActiveSession } from '../hooks/useActiveSession';
import { useSessionSocket } from '../hooks/useSessionSocket';
import { useAudioCapture } from '../hooks/useAudioCapture';
import { SessionControls } from '../features/session/session-controls';
import { FusionHero } from '../features/session/fusion-hero';
import { FacialAnalysisCard } from '../features/session/facial-analysis-card';
import { VoiceSignalsCard } from '../features/session/voice-signals-card';
import { EvidenceAnalysisCard } from '../features/session/evidence-analysis-card';
import { CurrentTranscript } from '../features/session/current-transcript';
import { Timeline } from '../components/timeline';
import { api } from '../lib/api';
import { AlertCircle, Wifi, WifiOff } from 'lucide-react';

interface AssessmentPageProps {
  sessionId?: string | null;
  onEndSession: (sessionId: string) => void;
  initialPaused?: boolean;
}

const FILLER_WORDS = new Set([
  'ok', 'okay', 'uh', 'uhh', 'um', 'umm', 'hmm', 'hm', 'ah', 'ahh',
  'yeah', 'yes', 'no', 'hey', 'hi', 'hello', 'noise', 'silence',
]);

function isMeaningfulTranscript(raw?: string): boolean {
  const txt = (raw || '').trim();
  if (!txt) return false;
  const lower = txt.toLowerCase();
  if (['<noise>', '[noise]', '<silence>', '[silence]', 'none', 'n/a'].includes(lower)) {
    return false;
  }
  const cleaned = lower.replace(/[^a-z0-9\s]/g, '').trim();
  const words = cleaned.split(/\s+/).filter(Boolean);
  const meaningful = words.filter((w) => !FILLER_WORDS.has(w));
  return words.length >= 3 && meaningful.length >= 1;
}

export const AssessmentPage: React.FC<AssessmentPageProps> = ({
  sessionId,
  onEndSession,
  initialPaused = false,
}) => {
  const { session } = useActiveSession(sessionId);
  const [sessionState, setSessionState] = useState(
    initialPaused ? 'PAUSED' : !sessionId ? 'IDLE' : session?.state || 'LIVE'
  );
  const [fusionSnapshot, setFusionSnapshot] = useState<any>(null);
  const [fusionHistory, setFusionHistory] = useState<Array<{ timestamp: string; value: number }>>([]);
  const [timelineEvents, setTimelineEvents] = useState<any[]>([]);
  const [facialObs, setFacialObs] = useState<any>(null);
  const [voiceObs, setVoiceObs] = useState<any>(null);
  const [voiceSignals, setVoiceSignals] = useState<
    Record<string, Array<{ timestamp: number; value: number }>>
  >({});
  const [evidenceFindings, setEvidenceFindings] = useState<any[]>([]);
  const [analyzingSentence, setAnalyzingSentence] = useState<string | null>(null);
  const [isAnalyzingEvidence, setIsAnalyzingEvidence] = useState(false);
  const [transcript, setTranscript] = useState('');
  const [transcriptTimestamp, setTranscriptTimestamp] = useState<number | null>(null);
  const [transcriptState, setTranscriptState] = useState<string>('LISTENING');
  const [finalSentences, setFinalSentences] = useState<any[]>([]);
  const [evidenceStatusMap, setEvidenceStatusMap] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(false);
  const [errorBanner, setErrorBanner] = useState<string | null>(null);

  useEffect(() => {
    if (session) {
      if (initialPaused) {
        setSessionState('PAUSED');
      } else {
        setSessionState(session.state || 'LIVE');
      }
      if (session.fusion_snapshot) {
        setFusionSnapshot(session.fusion_snapshot);
      }
      if (session.timeline) {
        setTimelineEvents(session.timeline);
      }
    }
  }, [session, initialPaused]);

  useEffect(() => {
    if (!sessionId) return;
    fetch(`/api/sessions/${sessionId}/timeline`)
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        if (data && Array.isArray(data.events) && data.events.length > 0) {
          setTimelineEvents(data.events);
        }
      })
      .catch(() => {
        // Ignore timeline fetch error
      });
  }, [sessionId]);

  const appendTimeline = useCallback((type: string, description: string, timestamp?: number) => {
    setTimelineEvents((prev) => [
      {
        id: `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
        timestamp: timestamp ?? Date.now() / 1000,
        type,
        description,
      },
      ...prev.slice(0, 49),
    ]);
  }, []);

  const handleSocketEvent = useCallback(
    (event: any) => {
      if (!event || !event.type) return;
      if (event.type === 'session_state') {
        if (event.payload?.state) {
          setSessionState(event.payload.state);
          appendTimeline(event.payload.state, `Session transitioned to ${event.payload.state}.`);
        }
      } else if (event.type === 'fusion_snapshot') {
        const snap = event.payload;
        setFusionSnapshot(snap);
        if (snap?.fusion_index != null) {
          const raw = Number(snap.fusion_index);
          const norm = raw > 1 ? raw / 100 : raw;
          const pct = Math.min(100, Math.max(0, Math.round(norm * 100)));
          const label = new Date().toLocaleTimeString([], {
            hour: '2-digit',
            minute: '2-digit',
            second: '2-digit',
          });
          setFusionHistory((prev) => [...prev.slice(-39), { timestamp: label, value: pct }]);
        }
      } else if (event.type === 'timeline_event') {
        const p = event.payload || {};
        appendTimeline(
          p.type || p.event_type || 'EVENT',
          p.description || p.message || 'Session event recorded.',
          typeof p.timestamp === 'number' ? p.timestamp : undefined
        );
      } else if (event.type === 'face_observation') {
        setFacialObs(event.payload);
      } else if (event.type === 'voice_observation') {
        setVoiceObs(event.payload);
        appendTimeline(
          'VOICE',
          `Voice window analyzed — ${event.payload?.verdict || 'Evaluated'} (${event.payload?.quality_status || 'OK'})`
        );
      } else if (event.type === 'voice_signal_window') {
        setVoiceSignals(event.payload || {});
      } else if (event.type === 'evidence_processing') {
        setTranscriptState('INDEXING');
        setIsAnalyzingEvidence(true);
        setAnalyzingSentence(event.payload?.statement || null);
      } else if (event.type === 'evidence_finding') {
        setTranscriptState('COMPLETED');
        setIsAnalyzingEvidence(false);
        const p = event.payload || {};
        const firstExcerpt = Array.isArray(p.excerpts) && p.excerpts.length > 0 ? p.excerpts[0] : null;
        const excerptText = firstExcerpt?.chunk_text || firstExcerpt?.text || '';
        const excerptPage = firstExcerpt?.page_number ?? firstExcerpt?.page ?? '?';
        const mapped = {
          sentence: p.sentence || p.statement || '',
          status: p.status || 'INSUFFICIENT_EVIDENCE',
          mappedLabel: p.mapped_class_label || '',
          sufficiency: p.evidence_sufficiency || '',
          inconsistencyIndex:
            p.inconsistency_index !== undefined ? p.inconsistency_index : null,
          citation:
            p.citation ||
            (firstExcerpt
              ? `Page ${excerptPage}`
              : p.mapped_class_label || 'Case Corpus'),
          explanation:
            p.explanation ||
            (excerptText
              ? `"${excerptText}"`
              : p.exclusion_reason || `Verdict: ${p.mapped_class_label || 'Evaluated'}`),
        };
        setEvidenceFindings((prev) => [mapped, ...prev]);
        setEvidenceStatusMap((prev) => {
          const next = { ...prev };
          const statusVal = mapped.status || 'PENDING';
          if (p.sentence_id) next[p.sentence_id] = statusVal;
          if (mapped.sentence) next[mapped.sentence.trim().toLowerCase()] = statusVal;
          return next;
        });
        appendTimeline('EVIDENCE', `Evidence finding: ${mapped.status} (${mapped.citation})`);
      } else if (event.type === 'transcript_current') {
        const text = event.payload?.text || '';
        if (!isMeaningfulTranscript(text)) return;
        setTranscript(text);
        if (event.payload?.timestamp != null) {
          setTranscriptTimestamp(event.payload.timestamp);
        }
        setTranscriptState('LIVE');
      } else if (event.type === 'transcript_finalized') {
        const text = event.payload?.text || '';
        if (!isMeaningfulTranscript(text)) return;
        setFinalSentences((prev) => [...prev, event.payload]);
        appendTimeline(
          'TRANSCRIPT',
          `Sentence #${event.payload?.sequence ?? '?'}: "${text}"`
        );
      } else if (event.type === 'worker_error' || event.type === 'session_error') {
        const msg = event.payload?.message || event.payload?.error || 'A worker reported an error.';
        setErrorBanner(msg);
        appendTimeline('ERROR', msg);
      }
    },
    [appendTimeline]
  );

  const { isConnected } = useSessionSocket({
    sessionId,
    onEvent: handleSocketEvent,
  });

  useAudioCapture({
    sessionId,
    enabled: Boolean(sessionId && sessionState === 'LIVE'),
    onError: useCallback((msg: string) => setErrorBanner(msg), []),
  });

  const handleStart = async () => {
    if (!sessionId) return;
    setLoading(true);
    setErrorBanner(null);
    try {
      await api.startSession(sessionId);
      setSessionState('LIVE');
    } catch (e: any) {
      setErrorBanner(e.message || 'Failed to start session');
    } finally {
      setLoading(false);
    }
  };

  const handlePause = async () => {
    if (!sessionId) return;
    setLoading(true);
    setErrorBanner(null);
    try {
      await api.pauseSession(sessionId);
      setSessionState('PAUSED');
    } catch (e: any) {
      setErrorBanner(e.message || 'Failed to pause session');
    } finally {
      setLoading(false);
    }
  };

  const handleResume = async () => {
    if (!sessionId) return;
    setLoading(true);
    setErrorBanner(null);
    try {
      await api.resumeSession(sessionId);
      setSessionState('LIVE');
    } catch (e: any) {
      setErrorBanner(e.message || 'Failed to resume session');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex flex-col gap-3 lg:h-full lg:min-h-0">
      {/* Tier 1: Full-Width Live Assessment Hero Command Bar */}
      <div className="bg-card px-5 py-2.5 rounded-xl border border-border shadow-card flex flex-wrap items-center justify-between gap-3 shrink-0">
        <div className="flex flex-wrap items-center gap-3 min-w-0">
          <h1 className="text-lg font-extrabold text-foreground tracking-tight leading-none">
            Live Assessment
          </h1>
          <span className="text-xs text-muted-foreground font-mono px-2 py-0.5 rounded bg-background border border-border truncate">
            {sessionId ? `Session ${sessionId.slice(0, 12)}` : 'No active session'}
          </span>
          <span
            className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-[11px] font-semibold border ${
              isConnected
                ? 'bg-success/10 text-success border-success/30'
                : 'bg-warning/10 text-warning border-warning/30'
            }`}
          >
            {isConnected ? (
              <>
                <Wifi className="w-3.5 h-3.5" aria-hidden="true" />
                <span>WS Live</span>
              </>
            ) : (
              <>
                <WifiOff className="w-3.5 h-3.5" aria-hidden="true" />
                <span>Offline</span>
              </>
            )}
          </span>
        </div>

        <SessionControls
          state={sessionState}
          onStart={handleStart}
          onPause={handlePause}
          onResume={handleResume}
          onEnd={() => sessionId && onEndSession(sessionId)}
          loading={loading}
        />
      </div>

      {errorBanner && (
        <div
          role="alert"
          className="px-3.5 py-2 bg-conflict/10 border border-conflict/30 text-conflict text-xs rounded-lg flex items-center gap-2 shrink-0"
        >
          <AlertCircle className="w-4 h-4 shrink-0" aria-hidden="true" />
          <span className="truncate">{errorBanner}</span>
        </div>
      )}

      {/* Middle Row: Left (Face + Transcript) | Right (Top: Truth Verification Score + Evidence | Bottom: Merged Voice Signals) */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-3 lg:flex-1 lg:min-h-0">
        <div className="xl:col-span-4 flex flex-col gap-3 lg:h-full lg:min-h-0">
          <FacialAnalysisCard
            sessionId={sessionId}
            state={sessionState}
            observation={facialObs}
          />
          <CurrentTranscript
            transcript={transcript}
            transcriptTimestamp={transcriptTimestamp}
            processingState={transcriptState}
            finalSentences={finalSentences}
            evidenceStatusMap={evidenceStatusMap}
            latestEvidenceStatus={evidenceFindings[0]?.status || null}
          />
        </div>

        <div className="xl:col-span-8 flex flex-col gap-3 lg:h-full lg:min-h-0">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3 lg:h-[46%] lg:min-h-[240px]">
            <FusionHero
              fusionSnapshot={fusionSnapshot}
              evidenceInconsistencyIndex={evidenceFindings[0]?.inconsistencyIndex ?? null}
            />
            <EvidenceAnalysisCard
              currentFinding={evidenceFindings[0] || null}
              analyzingSentence={analyzingSentence}
              isAnalyzing={isAnalyzingEvidence}
            />
          </div>
          <div className="lg:flex-1 lg:min-h-0">
            <VoiceSignalsCard signals={voiceSignals} observation={voiceObs} />
          </div>
        </div>
      </div>

      {/* Bottom Strip: Session Timeline with Truth Verification Score Trend Line Graph */}
      <div className="shrink-0 xl:h-[195px]">
        <Timeline events={timelineEvents} fusionHistory={fusionHistory} />
      </div>
    </div>
  );
};
