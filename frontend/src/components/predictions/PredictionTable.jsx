import React, { useState } from 'react';
import { Card } from '../ui/Card';
import { PredictionBadge } from './PredictionBadge';
import { formatScore, formatDate } from '../../utils/formatters';
import { Button } from '../ui/Button';
import { Eye, ChevronLeft, ChevronRight } from 'lucide-react';

export const PredictionTable = ({ predictions = [], onSelectPrediction }) => {
  const [currentPage, setCurrentPage] = useState(1);
  const pageSize = 8;

  const totalPages = Math.ceil(predictions.length / pageSize);
  const currentData = predictions.slice((currentPage - 1) * pageSize, currentPage * pageSize);

  return (
    <Card header={<h3 className="text-sm font-semibold text-text-primary">Flow-Level Classification Log</h3>}>
      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs text-text-secondary">
          <thead className="text-[11px] font-mono text-text-muted uppercase border-b border-surface-border bg-surface/50">
            <tr>
              <th className="py-2.5 px-3">Flow ID</th>
              <th className="py-2.5 px-3">Protocol</th>
              <th className="py-2.5 px-3">Duration</th>
              <th className="py-2.5 px-3">Traffic Rate</th>
              <th className="py-2.5 px-3">Classification</th>
              <th className="py-2.5 px-3">Confidence</th>
              <th className="py-2.5 px-3 text-right">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-surface-border">
            {currentData.map((flow) => (
              <tr key={flow.flow_id} className="hover:bg-surface-hover/50 transition-colors">
                <td className="py-2.5 px-3 font-mono text-text-primary font-medium">{flow.flow_id}</td>
                <td className="py-2.5 px-3 font-mono uppercase text-accent-cyan">{flow.protocol || 'TCP'}</td>
                <td className="py-2.5 px-3 font-mono">
                  {flow.duration !== undefined ? `${Number(flow.duration).toFixed(2)}s` : '0.00s'}
                </td>
                <td className="py-2.5 px-3 font-mono">
                  {flow.rate !== undefined ? `${Number(flow.rate).toFixed(2)} pkts/s` : '0.00 pkts/s'}
                </td>
                <td className="py-2.5 px-3">
                  <PredictionBadge status={flow.status} prediction={flow.prediction} />
                </td>
                <td className="py-2.5 px-3 font-mono">{formatScore(flow.confidence)}</td>
                <td className="py-2.5 px-3 text-right">
                  <Button
                    variant="ghost"
                    size="sm"
                    icon={Eye}
                    onClick={() => onSelectPrediction(flow)}
                  >
                    Details
                  </Button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Pagination Footer */}
      {totalPages > 1 && (
        <div className="mt-4 pt-3 border-t border-surface-border flex items-center justify-between text-xs">
          <span className="text-text-muted">
            Showing {(currentPage - 1) * pageSize + 1} to {Math.min(currentPage * pageSize, predictions.length)} of {predictions.length} flows
          </span>
          <div className="flex items-center gap-2">
            <Button
              variant="outline"
              size="sm"
              disabled={currentPage === 1}
              onClick={() => setCurrentPage((p) => p - 1)}
            >
              <ChevronLeft className="w-4 h-4" />
            </Button>
            <span className="font-mono text-text-secondary px-2">
              {currentPage} / {totalPages}
            </span>
            <Button
              variant="outline"
              size="sm"
              disabled={currentPage === totalPages}
              onClick={() => setCurrentPage((p) => p + 1)}
            >
              <ChevronRight className="w-4 h-4" />
            </Button>
          </div>
        </div>
      )}
    </Card>
  );
};
