import React from 'react';
import { render, screen } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { AssessmentPage } from '../../src/pages/assessment-page';

describe('AssessmentPage', () => {
  it('renders required accessible regions for session analysis', () => {
    render(<AssessmentPage sessionId="session-1" onEndSession={vi.fn()} />);

    expect(screen.getByText(/Facial Analysis/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Voice Analysis/i)).toBeInTheDocument();
    expect(screen.getAllByText(/Voice Signals/i).length).toBeGreaterThan(0);
    expect(screen.getByText(/Evidence Analysis/i)).toBeInTheDocument();
    expect(screen.getByText(/Current Transcript/i)).toBeInTheDocument();
    expect(screen.getAllByText(/Truth Verification Score/i).length).toBeGreaterThan(0);
    expect(screen.getByText(/Session Timeline/i)).toBeInTheDocument();
  });

  it('hides camera feed or shows paused message when session is paused', () => {
    // Testing paused state behavior via props or mock state
    render(<AssessmentPage sessionId="session-1" onEndSession={vi.fn()} initialPaused={true} />);
    expect(screen.getByText(/Camera paused/i)).toBeInTheDocument();
  });
});
