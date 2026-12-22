import React from 'react';
import { render, screen } from '@testing-library/react';
import { ReportReview } from '../../src/features/reports/report-review';
import { ReportSnapshotSchema } from '../../src/types/reports';
import { describe, it, expect } from 'vitest';

const mockSnapshot: ReportSnapshotSchema = {
  report_id: 'rep-123',
  case_id: 'case-123',
  case_title: 'Test Case',
  subject: { name: 'Asha Rao', age: 34, reference_label: 'SR-01', context: 'Witness' },
  session_id: 'sess-123',
  session_completed_at: new Date().toISOString(),
  fusion: { fusion_index: 0.85, display_state: 'READY', rationale: 'High confidence alignment.' },
  timeline: [],
  transcript: [
    {
      id: 'tr-1',
      sequence: 1,
      timestamp: 12.5,
      text: 'I was at the office during the time of transfer.',
      evidence_status: 'SUPPORTED',
      evidence: {
        status: 'SUPPORTED',
        mapped_class_label: 'SUPPORTED',
        evidence_sufficiency: 'SUFFICIENT',
        eligible_for_fusion: true,
        excerpts: [{ chunk_text: 'Badge log entry shows office entry at 09:00.', page_number: 3 }],
      },
    },
  ],
  face_findings: [],
  voice_findings: [],
  warnings: [],
};

describe('ReportReview', () => {
  it('renders report details, subject snapshot, and transcript items', () => {
    render(<ReportReview reportId="rep-123" snapshot={mockSnapshot} />);
    expect(screen.getByText(/Assessment Report/i)).toBeInTheDocument();
    expect(screen.getByText(/Asha Rao/i)).toBeInTheDocument();
    expect(screen.getByText(/I was at the office during the time of transfer./i)).toBeInTheDocument();
    expect(screen.getByText(/Badge log entry shows office entry at 09:00./i)).toBeInTheDocument();
  });
});
