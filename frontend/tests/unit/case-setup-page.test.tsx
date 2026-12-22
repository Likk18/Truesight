import React from 'react';
import { render, screen } from '@testing-library/react';
import { CaseSetupPage } from '../../src/pages/case-setup-page';
import { describe, it, expect, vi } from 'vitest';

describe('CaseSetupPage', () => {
  it('renders case setup heading and guided stepper', () => {
    render(<CaseSetupPage onStartAssessment={() => {}} />);
    expect(screen.getByText(/Case Setup & Readiness/i)).toBeInTheDocument();
    expect(screen.getByText(/Subject & Case/i)).toBeInTheDocument();
    expect(screen.getByText(/Evidence Corpus/i)).toBeInTheDocument();
    expect(screen.getByText(/Readiness & Start/i)).toBeInTheDocument();
  });
});
