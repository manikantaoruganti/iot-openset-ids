import React, { useState, useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import { AppLayout } from '../components/layout/AppLayout';
import { PageHeader } from '../components/layout/PageHeader';
import { Card } from '../components/ui/Card';
import { Select } from '../components/ui/Select';
import { Button } from '../components/ui/Button';
import { AnalysisSummary } from '../components/predictions/AnalysisSummary';
import { PredictionBadge } from '../components/predictions/PredictionBadge';
import { LoadingState } from '../components/feedback/LoadingState';
import { useApi } from '../hooks/useApi';
import { getDatasets } from '../services/datasetService';
import { analyzeDataset, getAnalysisResult, getAnalysisFlows } from '../services/predictionService';
import { Play, Filter, Search, ChevronLeft, ChevronRight, Eye, X, ShieldAlert } from 'lucide-react';
import { Input } from '../components/ui/Input';
import { formatScore, formatDate } from '../utils/formatters';

export const TrafficAnalysis = () => {
  const [searchParams] = useSearchParams();
  const initialAnalysisId = searchParams.get('id');

  const [selectedDataset, setSelectedDataset] = useState('');
  const [analyzing, setAnalyzing] = useState(false);
  const [analysisResult, setAnalysisResult] = useState(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState('ALL');

  // Server-side pagination state
  const [currentPage, setCurrentPage] = useState(1);
  const [pageSize, setPageSize] = useState(50);
  const [pagedFlows, setPagedFlows] = useState([]);
  const [totalFlows, setTotalFlows] = useState(0);
  const [loadingFlows, setLoadingFlows] = useState(false);

  // Selected flow modal drawer
  const [selectedModalFlow, setSelectedModalFlow] = useState(null);

  const { data: datasets, loading: loadingDatasets } = useApi(getDatasets);

  useEffect(() => {
    if (initialAnalysisId) {
      setAnalyzing(true);
      getAnalysisResult(initialAnalysisId)
        .then((res) => {
          if (res && res.summary) {
            setAnalysisResult(res);
          }
        })
        .finally(() => {
          setAnalyzing(false);
        });
    }
  }, [initialAnalysisId]);

  // Safely extract dataset items array regardless of backend payload structure
  const datasetList = Array.isArray(datasets)
    ? datasets
    : (datasets && Array.isArray(datasets.items))
    ? datasets.items
    : [];

  const handleRunAnalysis = async () => {
    if (!selectedDataset) return;
    setAnalyzing(true);
    try {
      const result = await analyzeDataset(selectedDataset);
      setAnalysisResult(result);
      setCurrentPage(1);
    } catch (err) {
      console.error(err);
    } finally {
      setAnalyzing(false);
    }
  };

  // Fetch paginated flows whenever analysisResult, currentPage, pageSize, or statusFilter changes
  useEffect(() => {
    const analysisId = analysisResult?.analysis_id;
    if (!analysisId) return;

    setLoadingFlows(true);
    const skip = (currentPage - 1) * pageSize;
    const cat = statusFilter === 'REJECTED'
      ? 'potential_unknown_attack'
      : statusFilter === 'KNOWN'
      ? 'known_attack'
      : statusFilter === 'NORMAL'
      ? 'normal'
      : undefined;

    getAnalysisFlows(analysisId, { skip, limit: pageSize, category: cat })
      .then((res) => {
        if (res && res.items) {
          setPagedFlows(res.items);
          setTotalFlows(res.total || 0);
        } else if (analysisResult?.predictions) {
          setPagedFlows(analysisResult.predictions.slice(skip, skip + pageSize));
          setTotalFlows(analysisResult.predictions.length);
        }
      })
      .catch((err) => {
        console.error('Failed to fetch flows:', err);
        if (analysisResult?.predictions) {
          setPagedFlows(analysisResult.predictions);
          setTotalFlows(analysisResult.predictions.length);
        }
      })
      .finally(() => {
        setLoadingFlows(false);
      });
  }, [analysisResult?.analysis_id, currentPage, pageSize, statusFilter]);

  // Client-side search filtering over current paged batch
  const filteredPredictions = pagedFlows.filter((p) => {
    if (!searchTerm) return true;
    return (
      (p.flow_id || '').toLowerCase().includes(searchTerm.toLowerCase()) ||
      (p.prediction || '').toLowerCase().includes(searchTerm.toLowerCase()) ||
      (p.protocol || '').toLowerCase().includes(searchTerm.toLowerCase())
    );
  });

  const totalPages = Math.max(1, Math.ceil(totalFlows / pageSize));

  return (
    <AppLayout>
      <div className="space-y-6">
        <PageHeader
          title="Traffic Flow Analysis"
          description="Execute deep learning inference models against network traffic captures."
        />

        {/* Dataset Selection Bar */}
        <Card>
          <div className="flex flex-col sm:flex-row items-end gap-4">
            <div className="flex-1">
              <Select
                label="Select Uploaded Dataset for Analysis"
                value={selectedDataset}
                onChange={(e) => setSelectedDataset(e.target.value)}
                options={[
                  { value: '', label: '-- Choose a dataset CSV --' },
                  ...datasetList.map((d) => ({
                    value: d.dataset_id,
                    label: `${d.filename} (${d.row_count || 0} rows)`,
                  })),
                ]}
              />
            </div>
            <Button
              variant="accent"
              icon={Play}
              isLoading={analyzing}
              disabled={!selectedDataset}
              onClick={handleRunAnalysis}
            >
              Start Model Inference
            </Button>
          </div>
        </Card>

        {analyzing && <LoadingState message="Running PyTorch MLP & Autoencoder Open-Set Inference..." />}

        {analysisResult && !analyzing && (
          <div className="space-y-6">
            <AnalysisSummary summary={analysisResult.summary} />

            {/* Filter and Search Bar */}
            <div className="flex flex-col sm:flex-row items-center justify-between gap-4">
              <div className="w-full sm:w-72">
                <Input
                  icon={Search}
                  placeholder="Search by Flow ID, classification..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                />
              </div>

              <div className="flex items-center gap-2 w-full sm:w-auto">
                <Filter className="w-4 h-4 text-text-muted" />
                <Select
                  value={statusFilter}
                  onChange={(e) => {
                    setStatusFilter(e.target.value);
                    setCurrentPage(1);
                  }}
                  options={[
                    { value: 'ALL', label: 'All Predictions' },
                    { value: 'REJECTED', label: 'Unseen / Rejected Only' },
                    { value: 'KNOWN', label: 'Known Attacks Only' },
                    { value: 'NORMAL', label: 'Normal Traffic Only' },
                  ]}
                />
                <Select
                  value={pageSize}
                  onChange={(e) => {
                    setPageSize(Number(e.target.value));
                    setCurrentPage(1);
                  }}
                  options={[
                    { value: 10, label: '10 / page' },
                    { value: 50, label: '50 / page' },
                    { value: 100, label: '100 / page' },
                  ]}
                />
              </div>
            </div>

            {/* Flow Table */}
            <Card header={<h3 className="text-sm font-semibold text-text-primary">Flow-Level Classification Log ({totalFlows} flows recorded)</h3>}>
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
                    {filteredPredictions.map((flow) => (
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
                            onClick={() => setSelectedModalFlow(flow)}
                          >
                            Details
                          </Button>
                        </td>
                      </tr>
                    ))}
                    {filteredPredictions.length === 0 && !loadingFlows && (
                      <tr>
                        <td colSpan={7} className="text-center py-6 text-text-muted">
                          No flows matching the current filter.
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>

              {/* Pagination Controls */}
              {totalPages > 1 && (
                <div className="mt-4 pt-3 border-t border-surface-border flex items-center justify-between text-xs">
                  <span className="text-text-muted">
                    Showing {(currentPage - 1) * pageSize + 1} to {Math.min(currentPage * pageSize, totalFlows)} of {totalFlows} flows
                  </span>
                  <div className="flex items-center gap-2">
                    <Button
                      variant="outline"
                      size="sm"
                      disabled={currentPage === 1 || loadingFlows}
                      onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
                    >
                      <ChevronLeft className="w-4 h-4" />
                    </Button>
                    <span className="font-mono text-text-secondary px-2">
                      {currentPage} / {totalPages}
                    </span>
                    <Button
                      variant="outline"
                      size="sm"
                      disabled={currentPage >= totalPages || loadingFlows}
                      onClick={() => setCurrentPage((p) => Math.min(totalPages, p + 1))}
                    >
                      <ChevronRight className="w-4 h-4" />
                    </Button>
                  </div>
                </div>
              )}
            </Card>

            {/* Flow Details Modal */}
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
                    <div className="p-2 rounded bg-primary/10 text-primary">
                      <ShieldAlert className="w-5 h-5" />
                    </div>
                    <div>
                      <h3 className="text-base font-bold text-text-primary font-mono">
                        {selectedModalFlow.flow_id}
                      </h3>
                      <p className="text-xs text-text-muted font-mono">
                        Analysis: {analysisResult.analysis_id}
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
                        <span className="text-text-primary">{selectedModalFlow.duration !== undefined ? `${Number(selectedModalFlow.duration).toFixed(4)}s` : '0.00s'}</span>
                      </div>
                      <div>
                        <span className="text-text-muted block text-[10px]">TRAFFIC RATE</span>
                        <span className="text-text-primary">{selectedModalFlow.rate !== undefined ? `${Number(selectedModalFlow.rate).toFixed(2)} pkts/s` : '0.00 pkts/s'}</span>
                      </div>
                      {selectedModalFlow.reconstruction_error !== undefined && selectedModalFlow.reconstruction_error !== null && (
                        <div className="col-span-2">
                          <span className="text-text-muted block text-[10px]">AUTOENCODER RECONSTRUCTION ERROR</span>
                          <span className="text-text-primary">{Number(selectedModalFlow.reconstruction_error).toFixed(4)}</span>
                        </div>
                      )}
                    </div>

                    <div className="p-3 bg-surface rounded-lg border border-surface-border space-y-2">
                      <span className="text-text-muted block text-[10px]">CLASSIFICATION & STATUS</span>
                      <div className="flex items-center gap-2">
                        <PredictionBadge status={selectedModalFlow.status} prediction={selectedModalFlow.prediction} />
                      </div>
                      <p className="text-[11px] text-text-secondary leading-relaxed">
                        {selectedModalFlow.rejection_reason || 'Classified using PyTorch MLP softmax confidence and autoencoder thresholds.'}
                      </p>
                    </div>
                  </div>

                  <div className="pt-2 flex justify-end">
                    <Button variant="secondary" size="sm" onClick={() => setSelectedModalFlow(null)}>
                      Close Details
                    </Button>
                  </div>
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </AppLayout>
  );
};
