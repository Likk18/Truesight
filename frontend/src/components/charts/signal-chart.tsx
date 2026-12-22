import React, { useState } from 'react';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
} from 'recharts';
import { Table2, LineChart as LineChartIcon } from 'lucide-react';
import { ChartTable } from './chart-table';

interface DataPoint {
  timestamp: number | string;
  value: number;
}

interface SignalChartProps {
  data: DataPoint[];
  signalName: string;
}

export const SignalChart: React.FC<SignalChartProps> = ({ data = [], signalName }) => {
  const [showTable, setShowTable] = useState(true);
  const latest = data.length > 0 ? data[data.length - 1] : null;

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <span className="text-sm font-bold text-foreground">{signalName}</span>
          {latest && (
            <span className="px-2 py-0.5 rounded bg-voice/10 text-voice text-xs font-mono font-semibold tabular-nums">
              {typeof latest.value === 'number' ? latest.value.toFixed(3) : latest.value}
            </span>
          )}
        </div>
        <button
          type="button"
          onClick={() => setShowTable((prev) => !prev)}
          className="text-xs font-semibold text-muted-foreground hover:text-foreground inline-flex items-center gap-1.5 px-2 py-1 rounded border border-border bg-background/60 transition-colors"
          aria-expanded={showTable}
        >
          {showTable ? <LineChartIcon className="w-3.5 h-3.5" /> : <Table2 className="w-3.5 h-3.5" />}
          <span>{showTable ? 'Hide Table' : 'Show Table'}</span>
        </button>
      </div>

      <div className="h-44 bg-background/50 rounded-lg border border-border p-2">
        {data.length === 0 ? (
          <div className="w-full h-full flex items-center justify-center text-xs text-muted-foreground">
            Awaiting signal stream...
          </div>
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={data} margin={{ top: 8, right: 8, left: -18, bottom: 0 }}>
              <defs>
                <linearGradient id="voiceSignalFill" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="hsl(207, 45%, 35%)" stopOpacity={0.28} />
                  <stop offset="95%" stopColor="hsl(207, 45%, 35%)" stopOpacity={0.02} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="hsl(31, 23%, 83%)" vertical={false} />
              <XAxis
                dataKey="timestamp"
                tick={{ fontSize: 11, fill: 'hsl(30, 8%, 37%)' }}
                axisLine={{ stroke: 'hsl(31, 23%, 83%)' }}
                tickLine={false}
              />
              <YAxis
                tick={{ fontSize: 11, fill: 'hsl(30, 8%, 37%)' }}
                axisLine={false}
                tickLine={false}
              />
              <Tooltip
                cursor={{ stroke: 'hsl(207, 45%, 35%)', strokeWidth: 1, strokeDasharray: '3 3' }}
                contentStyle={{
                  backgroundColor: 'hsl(40, 100%, 99%)',
                  borderColor: 'hsl(31, 23%, 83%)',
                  borderRadius: '0.5rem',
                  fontSize: '12px',
                  color: 'hsl(30, 7%, 12%)',
                }}
              />
              <Area
                type="monotone"
                dataKey="value"
                name={signalName}
                stroke="hsl(207, 45%, 35%)"
                strokeWidth={2}
                fill="url(#voiceSignalFill)"
                activeDot={{ r: 5, fill: 'hsl(207, 45%, 35%)', stroke: 'hsl(40, 100%, 99%)', strokeWidth: 2 }}
              />
            </AreaChart>
          </ResponsiveContainer>
        )}
      </div>

      {showTable && <ChartTable data={data} signalName={signalName} />}
    </div>
  );
};
