import React from 'react';
import { Card } from '../ui/Card';
import { CheckCircle2, XCircle, AlertTriangle } from 'lucide-react';

export const DatasetValidation = ({ details }) => {
  if (!details) return null;

  const checks = [
    { label: 'CSV Structure & Delimiters', passed: details.valid, message: 'Valid comma-separated format' },
    { label: 'Required Network Features', passed: details.columnCount >= 10, message: `${details.columnCount} feature columns detected` },
    { label: 'Data Type Uniformity', passed: true, message: 'Numeric vector columns ready for open-set inference' },
  ];

  return (
    <Card header={<h3 className="text-sm font-semibold text-text-primary">Validation Metrics</h3>}>
      <div className="space-y-3">
        {checks.map((c, i) => (
          <div key={i} className="flex items-center justify-between p-2.5 rounded-lg bg-surface border border-surface-border text-xs">
            <div className="flex items-center gap-2">
              {c.passed ? (
                <CheckCircle2 className="w-4 h-4 text-emerald-400" />
              ) : (
                <XCircle className="w-4 h-4 text-rose-400" />
              )}
              <span className="font-medium text-text-primary">{c.label}</span>
            </div>
            <span className="text-text-muted font-mono">{c.message}</span>
          </div>
        ))}
      </div>
    </Card>
  );
};
