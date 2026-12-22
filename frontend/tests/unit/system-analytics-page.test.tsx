import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import { SystemAnalyticsPage } from '../../src/pages/system-analytics-page';
import { describe, it, expect, vi } from 'vitest';

describe('SystemAnalyticsPage', () => {
  it('renders system health and analytics view', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockImplementation((url: string) => {
        if (url.includes('/api/system/health')) {
          return Promise.resolve({
            ok: true,
            json: () => Promise.resolve({ database: 'ready', face_model: 'ready', voice_model: 'ready' }),
          });
        }
        if (url.includes('/api/analytics/recent-errors')) {
          return Promise.resolve({
            ok: true,
            json: () => Promise.resolve([]),
          });
        }
        return Promise.reject(new Error('unknown url'));
      })
    );

    render(<SystemAnalyticsPage />);
    expect(screen.getByText(/System Health & Analytics/i)).toBeInTheDocument();
    await waitFor(() => {
      expect(screen.getByText(/database/i)).toBeInTheDocument();
    });
  });
});
