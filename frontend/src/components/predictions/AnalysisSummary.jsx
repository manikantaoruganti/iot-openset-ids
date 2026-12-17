import React from 'react';
import { Card } from '../ui/Card';
import { formatNumber } from '../../utils/formatters';

export const AnalysisSummary = ({ summary }) => {
  if (!summary) return null;

  return (
    <Card header={<h3 className="text-sm font-semibold text-text-primary">Analysis Run Metrics</h3>}>
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 text-xs font-mono">
        <div className="p-3 bg-surface border border-surface-border rounded-lg">
          <span className="text-text-muted block text-[10px]">TOTAL FLOWS ANALYZED</span>
          <span className="text-lg font-bold text-text-primary">{formatNumber(summary.total_flows)}</span>
        </div>
        <div className="p-3 bg-surface border border-surface-border rounded-lg">
          <span className="text-text-muted block text-[10px]">KNOWN ATTACKS</span>
          <span className="text-lg font-bold text-accent-rose">{formatNumber(summary.known_attacks)}</span>
        </div>
        <div className="p-3 bg-surface border border-surface-border rounded-lg">
          <span className="text-text-muted block text-[10px]">UNSEEN REJECTED</span>
          <span className="text-lg font-bold text-accent-amber">{formatNumber(summary.unseen_rejected)}</span>
        </div>
        <div className="p-3 bg-surface border border-surface-border rounded-lg">
          <span className="text-text-muted block text-[10px]">MODEL VERSION</span>
          <span className="text-sm font-bold text-primary">{summary.model_version || '1.0'}</span>
        </div>
      </div>
    </Card>
  );
};
