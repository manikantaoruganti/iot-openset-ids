import React from 'react';
import { Card } from '../ui/Card';
import { Badge } from '../ui/Badge';
import { formatDate, formatNumber } from '../../utils/formatters';
import { useNavigate } from 'react-router-dom';

export const RecentAnalysesTable = ({ analyses = [] }) => {
  const navigate = useNavigate();

  return (
    <Card header={<h3 className="text-sm font-semibold text-text-primary">Recent Analysis Runs</h3>}>
      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs text-text-secondary">
          <thead className="text-[11px] font-mono text-text-muted uppercase border-b border-surface-border bg-surface/50">
            <tr>
              <th className="py-2.5 px-3">Analysis ID</th>
              <th className="py-2.5 px-3">Dataset</th>
              <th className="py-2.5 px-3">Total Flows</th>
              <th className="py-2.5 px-3">Known Attacks</th>
              <th className="py-2.5 px-3">Unseen Rejected</th>
              <th className="py-2.5 px-3">Timestamp</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-surface-border">
            {analyses.map((row) => (
              <tr
                key={row.analysis_id}
                onClick={() => navigate(`/traffic?id=${row.analysis_id}`)}
                className="hover:bg-surface-hover/50 cursor-pointer transition-colors"
              >
                <td className="py-3 px-3 font-mono text-primary font-medium">{row.analysis_id}</td>
                <td className="py-3 px-3 font-medium text-text-primary">{row.dataset_id}</td>
                <td className="py-3 px-3 font-mono">{formatNumber(row.total_flows)}</td>
                <td className="py-3 px-3 font-mono text-accent-rose">
                  {formatNumber(row.known_attacks)}
                </td>
                <td className="py-3 px-3">
                  <Badge variant="warning">{formatNumber(row.unseen_rejected)}</Badge>
                </td>
                <td className="py-3 px-3 text-text-muted">{formatDate(row.created_at)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Card>
  );
};
