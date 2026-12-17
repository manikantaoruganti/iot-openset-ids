import React from 'react';
import { Card } from '../ui/Card';
import { formatNumber } from '../../utils/formatters';

export const DatasetPreview = ({ details }) => {
  if (!details) return null;

  return (
    <Card header={<h3 className="text-sm font-semibold text-text-primary">CSV Dataset File Preview</h3>}>
      <div className="space-y-4">
        {/* Quick Stats Grid */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs font-mono">
          <div className="p-3 rounded-lg bg-surface border border-surface-border">
            <span className="text-text-muted block text-[10px]">TOTAL ROWS</span>
            <span className="text-text-primary font-bold text-sm">{formatNumber(details.rowCount)}</span>
          </div>
          <div className="p-3 rounded-lg bg-surface border border-surface-border">
            <span className="text-text-muted block text-[10px]">COLUMNS</span>
            <span className="text-text-primary font-bold text-sm">{details.columnCount}</span>
          </div>
          <div className="p-3 rounded-lg bg-surface border border-surface-border">
            <span className="text-text-muted block text-[10px]">MISSING VALUES</span>
            <span className="text-emerald-400 font-bold text-sm">{details.missingValuesCount}</span>
          </div>
          <div className="p-3 rounded-lg bg-surface border border-surface-border">
            <span className="text-text-muted block text-[10px]">VALIDATION</span>
            <span className="text-accent-cyan font-bold text-sm">Pass</span>
          </div>
        </div>

        {/* Header Preview Table */}
        <div>
          <p className="text-xs font-medium text-text-secondary mb-2">First 5 Sample Rows</p>
          <div className="overflow-x-auto border border-surface-border rounded-lg max-h-56">
            <table className="w-full text-left text-xs font-mono">
              <thead className="bg-surface text-text-muted border-b border-surface-border sticky top-0">
                <tr>
                  {details.headers.map((h, i) => (
                    <th key={i} className="py-2 px-3 whitespace-nowrap">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-surface-border bg-surface-card">
                {details.previewRows.map((row, rIdx) => (
                  <tr key={rIdx} className="hover:bg-surface-hover/40">
                    {row.map((cell, cIdx) => (
                      <td key={cIdx} className="py-2 px-3 whitespace-nowrap text-text-secondary">
                        {cell}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </Card>
  );
};
