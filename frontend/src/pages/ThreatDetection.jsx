import React, { useState, useEffect } from 'react';
import { AppLayout } from '../components/layout/AppLayout';
import { PageHeader } from '../components/layout/PageHeader';
import { Card } from '../components/ui/Card';
import { Badge } from '../components/ui/Badge';
import { Button } from '../components/ui/Button';
import { Input } from '../components/ui/Input';
import { Select } from '../components/ui/Select';
import { useApi } from '../hooks/useApi';
import { getAnalysisResult } from '../services/predictionService';
import { getRecentAnalyses } from '../services/analyticsService';
import { DEMO_ANALYSES, DEMO_PREDICTIONS } from '../mocks/demoData';
import { IS_DEMO_MODE } from '../utils/constants';
import { ShieldAlert, Download, Search, X } from 'lucide-react';
import { formatScore, formatDate } from '../utils/formatters';
import apiClient from '../services/apiClient';

export const ThreatDetection = () => {
  const [selectedAnalysisId, setSelectedAnalysisId] = useState('');
  const [availableRuns, setAvailableRuns] = useState([]);
  const [filterType, setFilterType] = useState('UNSEEN');
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedModalFlow, setSelectedModalFlow] = useState(null);

  const { data: runsData } = useApi(getRecentAnalyses);

  useEffect(() => {
    let runs = [];
    if (runsData && runsData.length > 0) {
      runs = runsData;
    } else if (IS_DEMO_MODE) {
      runs = DEMO_ANALYSES;
    }
    setAvailableRuns(runs);
    if (runs.length > 0 && !selectedAnalysisId) {
      setSelectedAnalysisId(runs[0].analysis_id);
    }
  }, [runsData, selectedAnalysisId]);

  const { data: analysisData } = useApi(
    () => (selectedAnalysisId ? getAnalysisResult(selectedAnalysisId) : Promise.resolve(null)),
    Boolean(selectedAnalysisId)
  );

  const predictions = (analysisData?.predictions && analysisData.predictions.length > 0)
    ? analysisData.predictions
    : (IS_DEMO_MODE ? DEMO_PREDICTIONS : []);

  const filtered = predictions.filter((item) => {
    const matchesSearch =
      (item.flow_id || '').toLowerCase().includes(searchTerm.toLowerCase()) ||
      (item.prediction || '').toLowerCase().includes(searchTerm.toLowerCase());
    if (filterType === 'UNSEEN') return matchesSearch && item.status === 'Unseen / Rejected';
    if (filterType === 'KNOWN') return matchesSearch && item.status === 'Known Attack';
    if (filterType === 'NORMAL') return matchesSearch && item.status === 'Normal';
    return matchesSearch;
  });

  const exportToCSV = async () => {
    if (!selectedAnalysisId) return;
    try {
      // Fetch full set of matching flows from server up to 500 records
      const cat = filterType === 'UNSEEN'
        ? 'potential_unknown_attack'
        : filterType === 'KNOWN'
        ? 'known_attack'
        : filterType === 'NORMAL'
        ? 'normal'
        : undefined;

      const res = await apiClient.get(`/api/v1/predictions/${selectedAnalysisId}/flows`, {
        params: { skip: 0, limit: 500, category: cat }
      });
      const dataToExport = res?.items && res.items.length > 0 ? res.items : filtered;

      if (!dataToExport.length) return;
      const headers = ['Flow ID', 'Protocol', 'Duration', 'Rate', 'Classification', 'Confidence', 'Reconstruction Error', 'Rejection Reason'];
      const rows = dataToExport.map((f) => [
        f.flow_id,
        f.protocol || 'TCP',
        f.duration || 0,
        f.rate || 0,
        f.prediction,
        f.confidence,
        f.reconstruction_error || '',
        `"${f.rejection_reason || ''}"`,
      ]);
      const csvContent = 'data:text/csv;charset=utf-8,' + [headers.join(','), ...rows.map((r) => r.join(','))].join('\n');
      const encodedUri = encodeURI(csvContent);
      const link = document.createElement('a');
      link.setAttribute('href', encodedUri);
      link.setAttribute('download', `threat_analysis_${selectedAnalysisId || 'export'}.csv`);
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
    } catch (err) {
      console.error('Export error:', err);
    }
  };

  return (
    <AppLayout>
      <div className="space-y-6">
        <PageHeader
          title="Threat Investigation & Unknown Rejections"
          description="Inspect identified network attack vectors and rejected open-set traffic flows."
          actions={
            <Button variant="outline" icon={Download} onClick={exportToCSV} disabled={!filtered.length}>
              Export Filtered CSV
            </Button>
          }
        />

        {/* Filters */}
        <Card>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <Select
              label="Select Analysis Run"
              value={selectedAnalysisId}
              onChange={(e) => setSelectedAnalysisId(e.target.value)}
              options={availableRuns.map((a) => ({
                value: a.analysis_id,
                label: `${a.analysis_id} — ${a.dataset_id || a.dataset_filename || 'Analysis'}`,
              }))}
            />
            <Select
              label="Filter Category"
              value={filterType}
              onChange={(e) => setFilterType(e.target.value)}
              options={[
                { value: 'UNSEEN', label: 'Unseen / Rejected Traffic Only' },
                { value: 'KNOWN', label: 'Known Attacks Only' },
                { value: 'NORMAL', label: 'Normal Traffic' },
                { value: 'ALL', label: 'Show All Flows' },
              ]}
            />
            <Input
              label="Search"
              icon={Search}
              placeholder="Filter by Flow ID or classification..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
            />
          </div>
        </Card>

        {/* Results List */}
        <Card header={<h3 className="text-sm font-semibold text-text-primary">Detected Flow Records ({filtered.length})</h3>}>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs text-text-secondary">
              <thead className="text-[11px] font-mono text-text-muted uppercase border-b border-surface-border bg-surface/50">
                <tr>
                  <th className="py-2.5 px-3">Flow ID</th>
                  <th className="py-2.5 px-3">Protocol</th>
                  <th className="py-2.5 px-3">Duration</th>
                  <th className="py-2.5 px-3">Classification</th>
                  <th className="py-2.5 px-3">Confidence</th>
                  <th className="py-2.5 px-3">Rejection Analysis</th>
                  <th className="py-2.5 px-3 text-right">Details</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-surface-border">
                {filtered.map((flow) => (
                  <tr key={flow.flow_id} className="hover:bg-surface-hover/50">
                    <td className="py-3 px-3 font-mono text-primary font-medium">{flow.flow_id}</td>
                    <td className="py-3 px-3 font-mono uppercase text-accent-cyan">{flow.protocol || 'TCP'}</td>
                    <td className="py-3 px-3 font-mono">
                      {flow.duration !== undefined ? `${Number(flow.duration).toFixed(2)}s` : '—'}
                    </td>
                    <td className="py-3 px-3">
                      {flow.status === 'Unseen / Rejected' ? (
                        <Badge variant="warning">REJECTED (UNSEEN)</Badge>
                      ) : flow.status === 'Known Attack' ? (
                        <Badge variant="danger">{flow.prediction}</Badge>
                      ) : (
                        <Badge variant="success">Normal</Badge>
                      )}
                    </td>
                    <td className="py-3 px-3 font-mono">{formatScore(flow.confidence)}</td>
                    <td className="py-3 px-3 text-text-muted truncate max-w-xs">
                      {flow.rejection_reason || 'Within known class activation bounds'}
                    </td>
                    <td className="py-3 px-3 text-right">
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => setSelectedModalFlow(flow)}
                      >
                        Inspect
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>

        {/* Modal Drawer for Flow Investigation */}
        {selectedModalFlow && (
          <div className="fixed inset-0 z-50 bg-slate-950/80 backdrop-blur-sm flex items-center justify-center p-4">
            <div className="bg-surface-card border border-surface-border rounded-xl max-w-lg w-full p-6 space-y-4 shadow-2xl relative">
              <button
                onClick={() => setSelectedModalFlow(null)}
                className="absolute top-4 right-4 text-text-muted hover:text-text-primary"
              >
                <X className="w-5 h-5" />
              </button>

              <div className="flex items-center gap-3 border-b border-surface-border pb-3">
                <div className="p-2 rounded bg-amber-500/10 text-amber-400">
                  <ShieldAlert className="w-5 h-5" />
                </div>
                <div>
                  <h3 className="text-base font-bold text-text-primary font-mono">
                    {selectedModalFlow.flow_id}
                  </h3>
                  <p className="text-xs text-text-muted font-mono">
                    Timestamp: {formatDate(selectedModalFlow.timestamp)}
                  </p>
                </div>
              </div>

              <div className="space-y-3 text-xs font-mono">
                <div className="grid grid-cols-2 gap-2 p-3 bg-surface rounded-lg border border-surface-border">
                  <div>
                    <span className="text-text-muted block text-[10px]">PROTOCOL</span>
                    <span className="text-text-primary uppercase">{selectedModalFlow.protocol || 'TCP'}</span>
                  </div>
                  <div>
                    <span className="text-text-muted block text-[10px]">CONFIDENCE</span>
                    <span className="text-text-primary">{formatScore(selectedModalFlow.confidence)}</span>
                  </div>
                  <div>
                    <span className="text-text-muted block text-[10px]">DURATION</span>
                    <span className="text-text-primary">{selectedModalFlow.duration !== undefined ? `${Number(selectedModalFlow.duration).toFixed(4)}s` : '—'}</span>
                  </div>
                  <div>
                    <span className="text-text-muted block text-[10px]">TRAFFIC RATE</span>
                    <span className="text-text-primary">{selectedModalFlow.rate !== undefined ? `${Number(selectedModalFlow.rate).toFixed(2)} pkts/s` : '—'}</span>
                  </div>
                  {selectedModalFlow.reconstruction_error !== undefined && selectedModalFlow.reconstruction_error !== null && (
                    <div className="col-span-2">
                      <span className="text-text-muted block text-[10px]">AUTOENCODER RECONSTRUCTION ERROR</span>
                      <span className="text-text-primary">{Number(selectedModalFlow.reconstruction_error).toFixed(4)}</span>
                    </div>
                  )}
                </div>

                <div className="p-3 bg-surface rounded-lg border border-surface-border space-y-2">
                  <span className="text-text-muted block text-[10px]">CLASSIFICATION</span>
                  <div className="flex items-center gap-2">
                    <span className="text-base font-bold text-amber-400">
                      {selectedModalFlow.prediction}
                    </span>
                  </div>
                  <p className="text-[11px] text-text-secondary leading-relaxed">
                    {selectedModalFlow.rejection_reason || 'Classified within PyTorch MLP softmax confidence and autoencoder thresholds.'}
                  </p>
                </div>
              </div>

              <div className="pt-2 flex justify-end">
                <Button variant="secondary" size="sm" onClick={() => setSelectedModalFlow(null)}>
                  Close Drawer
                </Button>
              </div>
            </div>
          </div>
        )}
      </div>
    </AppLayout>
  );
};
