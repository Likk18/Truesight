import React from 'react';
import { render, screen } from '@testing-library/react';
import { PdfUploader } from '../../src/features/documents/pdf-uploader';
import { describe, it, expect } from 'vitest';

describe('PdfUploader', () => {
  it('renders upload instructions', () => {
    render(<PdfUploader caseId="test-case-id" />);
    expect(screen.getByText(/Evidence Documents \(PDF\)/i)).toBeInTheDocument();
    expect(screen.getByText(/Click or drag PDF evidence files here/i)).toBeInTheDocument();
  });
});
