import React from 'react';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
} from 'recharts';
import { Clock, AlertCircle, CheckCircle2, Play, Pause, Square } from 'lucide-react';

interface TimelineEvent {
  id?: string;
  timestamp: number | string;
  type: string;
  description: string;
}

interface FusionPoint {
  timestamp: string;
  value: number;
}

interface TimelineProps {
  events: TimelineEvent[];
  fusionHistory?: FusionPoint[];
}

export const Timeline: React.FC<TimelineProps> = ({ events = [], fusionHistory = [] }) => {
  const getIcon = (type: string) => {
    const upper = (type || '').toUpperCase();
    if (upper.includes('START') || upper.includes('LIVE')) {
      return <Play className="w-3 h-3 text-success" />;
    }
    if (upper.includes('PAUSE') || upper.includes('DISCONNECT')) {
      return <Pause className="w-3 h-3 text-warning" />;
    }
    if (upper.includes('RESUME')) {
      return <Play className="w-3 h-3 text-voice" />;
    }
    if (upper.includes('END') || upper.includes('COMPLETED')) {
      return <Square className="w-3 h-3 text-primary" />;
    }
    if (upper.includes('ERROR') || upper.includes('FAIL')) {
      return <AlertCircle className="w-3 h-3 text-conflict" />;
    }
    return <CheckCircle2 className="w-3 h-3 text-muted-foreground" />;
  };

  return (
    <section
      className="bg-card p-3.5 rounded-xl border border-border shadow-card flex flex-col h-full min-h-0"
      aria-label="Session Timeline"
    >
      <div className="flex items-center justify-between gap-2 mb-2 shrink-0">
        <h3 className="text-sm font-bold text-foreground flex items-center gap-2">
          <Clock className="w-4 h-4 text-primary" aria-hidden="true" />
          <span>Session Timeline &bull; Truth Verification Score Trend</span>
        </h3>
        <span className="text-[11px] text-muted-foreground tabular-nums">
          {fusionHistory.length} pts &bull; {events.length} events
        </span>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-3 flex-1 min-h-0">
        {/* Left: Unified Fusion Index Line Graph */}
        <div className="xl:col-span-8 bg-background/60 rounded-lg border border-border p-2 h-full min-h-[120px]">
          {fusionHistory.length === 0 ? (
            <div className="w-full h-full flex items-center justify-center text-xs text-muted-foreground">
              Awaiting Truth Verification Score readings...
            </div>
          ) : (
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={fusionHistory} margin={{ top: 8, right: 12, left: -10, bottom: 2 }}>
                <defs>
                  <linearGradient id="fusionTrendFill" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="hsl(11, 50%, 48%)" stopOpacity={0.28} />
                    <stop offset="95%" stopColor="hsl(11, 50%, 48%)" stopOpacity={0.02} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="hsl(31, 23%, 83%)" vertical={false} />
                <XAxis
                  dataKey="timestamp"
                  tick={{ fontSize: 10, fill: 'hsl(30, 8%, 37%)' }}
                  axisLine={{ stroke: 'hsl(31, 23%, 83%)' }}
                  tickLine={false}
                />
                <YAxis
                  domain={[0, 100]}
                  ticks={[0, 25, 50, 75, 100]}
                  tickFormatter={(v) => `${v}%`}
                  tick={{ fontSize: 10, fill: 'hsl(30, 8%, 37%)' }}
                  axisLine={false}
                  tickLine={false}
                  width={42}
                />
                <Tooltip
                  formatter={(v: any) => [`${v}%`, 'Truth Verification Score']}
                  cursor={{ stroke: 'hsl(11, 50%, 48%)', strokeWidth: 1, strokeDasharray: '3 3' }}
                  contentStyle={{
                    backgroundColor: 'hsl(40, 100%, 99%)',
                    borderColor: 'hsl(31, 23%, 83%)',
                    borderRadius: '0.5rem',
                    fontSize: '11px',
                    color: 'hsl(30, 7%, 12%)',
                  }}
                />
                <Area
                  type="monotone"
                  dataKey="value"
                  name="Truth Verification Score"
                  stroke="hsl(11, 50%, 48%)"
                  strokeWidth={2.25}
                  fill="url(#fusionTrendFill)"
                  activeDot={{ r: 4.5, fill: 'hsl(11, 50%, 48%)', stroke: 'hsl(40, 100%, 99%)', strokeWidth: 1.5 }}
                  isAnimationActive={false}
                />
              </AreaChart>
            </ResponsiveContainer>
          )}
        </div>

        {/* Right: Compact scrollable event log */}
        <div className="xl:col-span-4 space-y-1.5 overflow-y-auto pr-1 min-h-0 max-h-36 xl:max-h-full">
          {events.length === 0 ? (
            <p className="text-xs text-muted-foreground p-2">No events recorded yet.</p>
          ) : (
            events.map((evt, idx) => (
              <div
                key={evt.id || idx}
                className="flex items-start gap-2 text-[11px] px-2.5 py-1.5 rounded-md bg-background/60 border border-border/60"
              >
                <div className="p-1 bg-card rounded border border-border shrink-0 mt-0.5">
                  {getIcon(evt.type)}
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-bold text-foreground truncate">{evt.type}</span>
                    <span className="text-[10px] text-muted-foreground font-mono tabular-nums shrink-0">
                      {typeof evt.timestamp === 'number'
                        ? new Date(evt.timestamp * 1000).toLocaleTimeString()
                        : evt.timestamp}
                    </span>
                  </div>
                  <p className="text-muted-foreground truncate">{evt.description}</p>
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    </section>
  );
};
