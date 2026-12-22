import React from 'react';
import { render, screen } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import { SignalChart } from '../../src/components/charts/signal-chart';
import { ChartTable } from '../../src/components/charts/chart-table';

describe('SignalChart and ChartTable', () => {
  const mockData = [
    { timestamp: 0, value: 0.5 },
    { timestamp: 1, value: 0.8 },
    { timestamp: 2, value: 0.3 },
  ];

  it('renders chart and associated data table for accessibility', () => {
    render(<SignalChart data={mockData} signalName="Pitch Variability" />);
    expect(screen.getByText('Pitch Variability')).toBeInTheDocument();
  });

  it('renders chart table with timestamp and value rows', () => {
    render(<ChartTable data={mockData} signalName="Pitch Variability" />);
    expect(screen.getByText('Timestamp')).toBeInTheDocument();
    expect(screen.getByText('Value')).toBeInTheDocument();
    expect(screen.getByText('0.8')).toBeInTheDocument();
  });
});
