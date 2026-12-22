import React, { useState, useEffect } from 'react';
import { api } from '../lib/api';
import { StatusBadge } from '../components/status-badge';
import { Shield, Cpu, AlertTriangle } from 'lucide-react';

export const SystemAnalyticsPage: React.FC = () => {
  const [health, setHealth] = useState<Record<string, any> | null>(null);
  const [recentErrors, setRecentErrors] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const load = async () => {
      try {
        const [h, errs] = await Promise.all([
          api.getSystemHealth(),
          fetch('/api/analytics/recent-errors').then((r) => (r.ok ? r.json() : [])),
        ]);
        setHealth(h);
        setRecentErrors(Array.isArray(errs) ? errs : []);
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    };
    load();
  }, []);

  const healthEntries = health
    ? [
        { label: 'Database', value: health.database || 'unknown' },
        { label: 'Face Model Weights', value: health.face_model || 'unknown' },
        { label: 'Voice Deception Model', value: health.voice_model || 'unknown' },
        { label: 'Camera Device', value: health.camera || 'unknown' },
        { label: 'Microphone Input', value: health.microphone || 'unknown' },
        { label: 'Gemini API Provider', value: health.gemini_provider || 'unknown' },
        { label: 'Groq API Provider', value: health.groq_provider || 'unknown' },
      ]
    : [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold text-foreground tracking-tight">
          System Health & Analytics
        </h1>
        <p className="text-sm text-muted-foreground mt-1">
          Operational diagnostics for local model runtimes, provider connectivity, and recent errors.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <section className="bg-card p-6 rounded-xl border border-border shadow-card space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-bold text-foreground flex items-center gap-2">
              <Cpu className="w-4 h-4 text-primary" />
              <span>Model & Provider Status</span>
            </h2>
            {health && (
              <span className="text-xs font-mono text-muted-foreground tabular-nums">
                Active Workers: {health.active_workers ?? 0}
              </span>
            )}
          </div>

          {loading ? (
            <p className="text-xs text-muted-foreground">Loading system status...</p>
          ) : (
            <div className="space-y-2.5">
              {healthEntries.map((item) => (
                <div
                  key={item.label}
                  className="flex items-center justify-between p-3 bg-background/70 border border-border/70 rounded-lg"
                >
                  <span className="text-sm font-medium text-foreground">{item.label}</span>
                  <StatusBadge status={String(item.value).toUpperCase()} label={String(item.value)} />
                </div>
              ))}
            </div>
          )}
        </section>

        <div className="space-y-6">
          <section className="bg-card p-6 rounded-xl border border-border shadow-card space-y-3">
            <h2 className="text-base font-bold text-foreground flex items-center gap-2">
              <Shield className="w-4 h-4 text-primary" />
              <span>Runtime Architecture</span>
            </h2>
            <div className="space-y-2 text-sm text-muted-foreground">
              <p>
                Public Endpoint: <strong className="text-foreground font-mono">http://localhost:8000</strong>
              </p>
              <p>
                Architecture: <strong className="text-foreground">Single-port FastAPI + Static React</strong>
              </p>
              <p>
                Local Artifact Store: <strong className="text-foreground font-mono">./data</strong>
              </p>
            </div>
          </section>

          <section className="bg-card p-6 rounded-xl border border-border shadow-card space-y-3">
            <h2 className="text-base font-bold text-foreground flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 text-warning" />
              <span>Recent Diagnostics & Errors</span>
            </h2>
            {recentErrors.length === 0 ? (
              <p className="text-xs text-muted-foreground">
                No recent session or worker errors recorded.
              </p>
            ) : (
              <div className="space-y-2 max-h-60 overflow-y-auto pr-1">
                {recentErrors.map((err, i) => (
                  <div
                    key={err.id || i}
                    className="p-3 rounded-lg bg-conflict/5 border border-conflict/20 text-xs space-y-1"
                  >
                    <div className="flex items-center justify-between font-semibold text-conflict">
                      <span>{err.component}</span>
                      <span className="font-mono text-muted-foreground">
                        {err.timestamp ? new Date(err.timestamp).toLocaleString() : ''}
                      </span>
                    </div>
                    <p className="text-foreground">{err.error}</p>
                  </div>
                ))}
              </div>
            )}
          </section>
        </div>
      </div>
    </div>
  );
};
