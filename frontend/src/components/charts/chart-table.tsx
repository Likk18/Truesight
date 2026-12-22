import React from 'react';

interface DataPoint {
  timestamp: number | string;
  value: number;
}

interface ChartTableProps {
  data: DataPoint[];
  signalName: string;
}

export const ChartTable: React.FC<ChartTableProps> = ({ data = [], signalName }) => {
  return (
    <div className="mt-3 overflow-x-auto rounded-lg border border-border" aria-label={`${signalName} Data Table`}>
      <div className="px-3 py-2 bg-surface-muted/60 border-b border-border flex items-center justify-between">
        <h4 className="text-xs font-semibold text-foreground">{signalName} Tabular View</h4>
        <span className="text-xs text-muted-foreground tabular-nums">{data.length} pts</span>
      </div>
      <table className="min-w-full divide-y divide-border text-xs">
        <thead className="bg-background/70">
          <tr>
            <th className="px-3 py-2 text-left font-semibold text-muted-foreground uppercase tracking-wider">
              Timestamp
            </th>
            <th className="px-3 py-2 text-right font-semibold text-muted-foreground uppercase tracking-wider">
              Value
            </th>
          </tr>
        </thead>
        <tbody className="divide-y divide-border bg-card">
          {data.length === 0 ? (
            <tr>
              <td colSpan={2} className="px-3 py-3 text-center text-muted-foreground">
                No data points recorded
              </td>
            </tr>
          ) : (
            data.map((pt, idx) => (
              <tr key={idx} className="hover:bg-background/40 transition-colors">
                <td className="px-3 py-2 text-foreground font-mono tabular-nums">{pt.timestamp}</td>
                <td className="px-3 py-2 text-right text-muted-foreground font-mono tabular-nums">{pt.value}</td>
              </tr>
            ))
          )}
        </tbody>
      </table>
    </div>
  );
};
