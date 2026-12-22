import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { AssessmentPage } from '../../src/pages/assessment-page';

describe('Session Reconnect Integration', () => {
  it('replaces state with server snapshot on reconnect and does not auto-resume', async () => {
    // Mock fetch for session state snapshot
    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({
        id: 'session-1',
        state: 'PAUSED',
        fusion_snapshot: { fusion_index: 0.42, display_state: 'INCONCLUSIVE' },
        timeline: [],
      }),
    } as any);

    render(<AssessmentPage sessionId="session-1" onEndSession={vi.fn()} />);

    await waitFor(() => {
      expect(screen.getAllByText(/PAUSED/i).length).toBeGreaterThan(0);
    });
  });
});
