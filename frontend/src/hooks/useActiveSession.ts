import { useState, useEffect } from 'react';
import { api } from '../lib/api';

export function useActiveSession(sessionId?: string | null) {
  const [session, setSession] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!sessionId) {
      setSession(null);
      return;
    }
    setLoading(true);
    api.getSession(sessionId)
      .then((data) => {
        setSession(data);
        setError(null);
      })
      .catch((err) => {
        setError(err.message || 'Failed to load session');
      })
      .finally(() => setLoading(false));
  }, [sessionId]);

  return { session, setSession, loading, error };
}
