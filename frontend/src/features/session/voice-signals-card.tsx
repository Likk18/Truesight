import React, { useMemo } from 'react';
import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
} from 'recharts';
import { Mic } from 'lucide-react';

interface SignalPoint {
  timestamp: number | string;
  value: number;
}

interface VoiceSignalsCardProps {
  signals?: Record<string, SignalPoint[]>;
  observation?: any;
}

export const VoiceSignalsCard: React.FC<VoiceSignalsCardProps> = ({
  signals = {},
  observation,
}) => {
  const verdict = observation?.verdict || 'Awaiting';
  const quality = observation?.quality_status || 'PENDING';
  const score = observation?.score != null ? Number(observation.score) : null;
  const scorePct =
    score != null
      ? Math.min(100, Math.max(0, Math.round((score > 1 ? score / 100 : score) * 100)))
      : 0;
  const confidence = observation?.confidence != null ? Number(observation.confidence) : null;

  const isDeceptive = String(verdict).toLowerCase().includes('decept');
  const isTruthful = String(verdict).toLowerCase().includes('truth');
  const indicatorTone = isDeceptive
    ? 'bg-conflict/10 border-conflict/30 text-conflict'
    : isTruthful
    ? 'bg-success/10 border-success/30 text-success'
    : 'bg-background/70 border-border text-foreground';

  const qualityGood =
    String(quality).toUpperCase() === 'GOOD' || String(quality).toUpperCase() === 'READY';
  const qualityTone = qualityGood
    ? 'bg-success/10 border-success/30 text-success'
    : 'bg-background/70 border-border text-foreground';

  // Merge Pitch Variability, Jitter, and Shimmer by timestamp into one dataset
  const mergedData = useMemo(() => {
    const pitchArr = signals['Pitch Variability'] || [];
    const jitterArr = signals['Jitter'] || [];
    const shimmerArr = signals['Shimmer'] || [];
    const byTs = new Map<string, { timestamp: string; pitch?: number; jitter?: number; shimmer?: number }>();

    const upsert = (arr: SignalPoint[], field: 'pitch' | 'jitter' | 'shimmer') => {
      for (const pt of arr) {
        const key = String(pt.timestamp);
        const existing = byTs.get(key) || { timestamp: key };
        existing[field] = Number(pt.value);
        byTs.set(key, existing);
      }
    };

    upsert(pitchArr, 'pitch');
    upsert(jitterArr, 'jitter');
    upsert(shimmerArr, 'shimmer');

    return Array.from(byTs.values()).sort((a, b) => Number(a.timestamp) - Number(b.timestamp));
  }, [signals]);

  const timeRange =
    mergedData.length >= 2
      ? `${mergedData[0].timestamp}s to ${mergedData[mergedData.length - 1].timestamp}s`
      : mergedData.length === 1
      ? `${mergedData[0].timestamp}s`
      : 'waiting for audio';

  return (
    <section
      className="bg-card p-3.5 rounded-xl border border-border shadow-card flex flex-col h-full min-h-0"
      aria-label="Voice Signals"
    >
      <div className="flex items-center justify-between gap-2 mb-2.5 shrink-0">
        <h3 className="text-sm font-bold text-foreground flex items-center gap-2">
          <Mic className="w-4 h-4 text-voice" aria-hidden="true" />
          <span>Voice Signals</span>
        </h3>
        <span className="text-[11px] text-muted-foreground font-medium">
          Pitch &bull; Jitter &bull; Shimmer
        </span>
      </div>

      {/* Left: 3 Stacked KPI Tiles | Right: Single Merged 3-Line Chart */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-3 flex-1 min-h-0 items-stretch">
        {/* Stacked Voice Analysis Metrics */}
        <div className="lg:col-span-4 flex flex-col gap-2 min-h-0" aria-label="Voice Analysis">
          <div
            className={`flex-1 rounded-xl border px-3 py-2 flex flex-col items-center justify-center text-center min-h-0 ${indicatorTone}`}
          >
            <span className="text-[10px] font-bold uppercase tracking-wider text-muted-foreground">
              Indicator
            </span>
            <span className="text-xl font-extrabold tracking-tight leading-tight">
              {verdict}
            </span>
            <span className="text-[10px] text-muted-foreground tabular-nums">
              {confidence != null ? `Conf ${Math.round(confidence * 100)}%` : 'Acoustic cue'}
            </span>
          </div>

          <div className="flex-1 rounded-xl border border-border bg-background/70 px-3 py-2 flex flex-col items-center justify-center text-center gap-1.5 min-h-0">
            <span className="text-[10px] font-bold uppercase tracking-wider text-muted-foreground">
              Score
            </span>
            <span className="text-xl font-extrabold text-voice tabular-nums leading-none">
              {score != null ? score.toFixed(2) : '--'}
            </span>
            <div className="w-full h-1.5 bg-surface-muted rounded-full overflow-hidden border border-border/60">
              <div
                className="h-full bg-voice rounded-full transition-all duration-300"
                style={{ width: `${score != null ? scorePct : 0}%` }}
              />
            </div>
            <span className="text-[10px] text-muted-foreground tabular-nums">
              Baseline threshold: 0.50
            </span>
          </div>

          <div
            className={`flex-1 rounded-xl border px-3 py-2 flex flex-col items-center justify-center text-center min-h-0 ${qualityTone}`}
          >
            <span className="text-[10px] font-bold uppercase tracking-wider text-muted-foreground">
              Quality
            </span>
            <span className="text-xl font-extrabold tracking-tight leading-tight">
              {quality === 'PENDING' ? 'Normal' : quality}
            </span>
            <span className="text-[10px] text-muted-foreground">
              {observation?.speech_detected === false ? 'Low signal' : 'Capture stream'}
            </span>
          </div>
        </div>

        {/* Merged 3-Line Graph */}
        <div className="lg:col-span-8 flex flex-col bg-background/60 rounded-xl border border-border p-3 min-h-[180px]">
          <div className="flex flex-wrap items-start justify-between gap-2 mb-2 shrink-0">
            <div>
              <h4 className="text-xs font-bold text-foreground">
                Merged Voice Signals (Pitch, Jitter, Shimmer)
              </h4>
              <p className="text-[10px] text-muted-foreground">
                Combined live waveform analysis over time ({timeRange})
              </p>
            </div>
            <div className="flex items-center gap-3 text-[11px] font-semibold text-foreground">
              <span className="inline-flex items-center gap-1.5">
                <span className="w-2.5 h-2.5 rounded-full bg-voice" aria-hidden="true" />
                Pitch Variability
              </span>
              <span className="inline-flex items-center gap-1.5">
                <span className="w-2.5 h-2.5 rounded-full bg-primary" aria-hidden="true" />
                Jitter
              </span>
              <span className="inline-flex items-center gap-1.5">
                <span className="w-2.5 h-2.5 rounded-full bg-evidence" aria-hidden="true" />
                Shimmer
              </span>
            </div>
          </div>

          <div className="flex-1 min-h-0">
            {mergedData.length === 0 ? (
              <div className="w-full h-full flex items-center justify-center text-xs text-muted-foreground">
                Awaiting live audio signal stream...
              </div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={mergedData} margin={{ top: 8, right: 8, left: -12, bottom: 2 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="hsl(31, 23%, 83%)" vertical={false} />
                  <XAxis
                    dataKey="timestamp"
                    tick={{ fontSize: 10, fill: 'hsl(30, 8%, 37%)' }}
                    axisLine={{ stroke: 'hsl(31, 23%, 83%)' }}
                    tickLine={false}
                  />
                  <YAxis
                    yAxisId="pitch"
                    tick={{ fontSize: 10, fill: 'hsl(207, 45%, 35%)' }}
                    axisLine={false}
                    tickLine={false}
                    width={42}
                  />
                  <YAxis
                    yAxisId="jitter"
                    orientation="right"
                    tick={{ fontSize: 10, fill: 'hsl(11, 50%, 48%)' }}
                    axisLine={false}
                    tickLine={false}
                    width={40}
                  />
                  <YAxis
                    yAxisId="shimmer"
                    orientation="right"
                    tick={{ fontSize: 10, fill: 'hsl(25, 27%, 38%)' }}
                    axisLine={false}
                    tickLine={false}
                    width={40}
                  />
                  <Tooltip
                    cursor={{ stroke: 'hsl(30, 7%, 12%)', strokeWidth: 1, strokeDasharray: '3 3', opacity: 0.35 }}
                    contentStyle={{
                      backgroundColor: 'hsl(40, 100%, 99%)',
                      borderColor: 'hsl(31, 23%, 83%)',
                      borderRadius: '0.5rem',
                      fontSize: '11px',
                      color: 'hsl(30, 7%, 12%)',
                    }}
                  />
                  <Line
                    yAxisId="pitch"
                    type="monotone"
                    dataKey="pitch"
                    name="Pitch Variability"
                    stroke="hsl(207, 45%, 35%)"
                    strokeWidth={2}
                    dot={{ r: 2.5, fill: 'hsl(207, 45%, 35%)' }}
                    isAnimationActive={false}
                    connectNulls
                  />
                  <Line
                    yAxisId="jitter"
                    type="monotone"
                    dataKey="jitter"
                    name="Jitter"
                    stroke="hsl(11, 50%, 48%)"
                    strokeWidth={2}
                    dot={{ r: 2.5, fill: 'hsl(11, 50%, 48%)' }}
                    isAnimationActive={false}
                    connectNulls
                  />
                  <Line
                    yAxisId="shimmer"
                    type="monotone"
                    dataKey="shimmer"
                    name="Shimmer"
                    stroke="hsl(25, 27%, 38%)"
                    strokeWidth={2}
                    dot={{ r: 2.5, fill: 'hsl(25, 27%, 38%)' }}
                    isAnimationActive={false}
                    connectNulls
                  />
                </LineChart>
              </ResponsiveContainer>
            )}
          </div>
        </div>
      </div>
    </section>
  );
};
