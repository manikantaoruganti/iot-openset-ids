import React from 'react';
import { AppLayout } from '../components/layout/AppLayout';
import { PageHeader } from '../components/layout/PageHeader';
import { Card } from '../components/ui/Card';
import { Badge } from '../components/ui/Badge';
import { useApi } from '../hooks/useApi';
import { getModels } from '../services/modelService';
import { formatPercent } from '../utils/formatters';
import { Cpu, AlertTriangle } from 'lucide-react';

export const ModelPerformance = () => {
  const { data: models, loading } = useApi(getModels);

  return (
    <AppLayout>
      <div className="space-y-6">
        <PageHeader
          title="Model Registry & Open-Set Evaluation"
          description="Inspect loaded PyTorch models, runtime availability, and verified offline evaluation metrics."
        />

        <div className="grid grid-cols-1 gap-6">
          {(models || []).map((model) => (
            <Card key={model.model_id} className="space-y-4">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-surface-border pb-3">
                <div className="flex items-center gap-3">
                  <div className="p-2.5 rounded-lg bg-primary/10 border border-primary/30 text-primary">
                    <Cpu className="w-5 h-5" />
                  </div>
                  <div>
                    <h3 className="text-base font-bold text-text-primary">{model.name}</h3>
                    <p className="text-xs font-mono text-text-muted">{model.version} ({model.architecture})</p>
                  </div>
                </div>
                <Badge variant={model.status === 'Active' ? 'success' : model.status === 'Error' ? 'danger' : 'neutral'}>
                  {model.status}
                </Badge>
              </div>

              <p className="text-xs text-text-secondary leading-relaxed">{model.description}</p>

              {model.loading_error && (
                <div className="p-3 bg-rose-500/10 border border-rose-500/30 rounded-lg flex items-center gap-2 text-xs text-rose-400 font-mono">
                  <AlertTriangle className="w-4 h-4 flex-shrink-0" />
                  <span>Model loading error: {model.loading_error}</span>
                </div>
              )}

              {/* Evaluation Metrics Grid (only shown when genuinely evaluated) */}
              {model.metrics ? (
                <div className="grid grid-cols-2 sm:grid-cols-5 gap-3 text-xs font-mono">
                  <div className="p-3 bg-surface border border-surface-border rounded-lg">
                    <span className="text-text-muted block text-[10px]">MACRO F1</span>
                    <span className="text-base font-bold text-text-primary">{formatPercent(model.metrics.macro_f1)}</span>
                  </div>
                  <div className="p-3 bg-surface border border-surface-border rounded-lg">
                    <span className="text-text-muted block text-[10px]">PRECISION</span>
                    <span className="text-base font-bold text-accent-cyan">{formatPercent(model.metrics.precision)}</span>
                  </div>
                  <div className="p-3 bg-surface border border-surface-border rounded-lg">
                    <span className="text-text-muted block text-[10px]">RECALL</span>
                    <span className="text-base font-bold text-emerald-400">{formatPercent(model.metrics.recall)}</span>
                  </div>
                  <div className="p-3 bg-surface border border-surface-border rounded-lg">
                    <span className="text-text-muted block text-[10px]">FALSE POSITIVE RATE</span>
                    <span className="text-base font-bold text-accent-rose">{formatPercent(model.metrics.false_positive_rate)}</span>
                  </div>
                  <div className="p-3 bg-surface border border-surface-border rounded-lg border-amber-500/30 bg-amber-500/5">
                    <span className="text-amber-400 block text-[10px]">UNSEEN ATTACK DETECTION</span>
                    <span className="text-base font-bold text-amber-300">{formatPercent(model.metrics.unseen_detection_rate)}</span>
                  </div>
                </div>
              ) : (
                <div className="p-3 bg-surface border border-surface-border rounded-lg text-xs text-text-muted font-mono space-y-1">
                  <p className="text-text-secondary font-semibold">
                    Offline test-set evaluation metrics not yet generated.
                  </p>
                  <p>
                    Run <span className="text-primary">ml/scripts/evaluate.py</span> against labeled test traffic to populate verified Macro-F1, Precision, Recall, FPR, Unseen Detection Rate, and Confusion Matrix.
                  </p>
                  {model.metadata?.validation_accuracy !== undefined && (
                    <p className="text-text-primary pt-1">
                      Recorded Training Validation Accuracy (known classes): {formatPercent(model.metadata.validation_accuracy)}
                    </p>
                  )}
                </div>
              )}

              {/* Confusion Matrix if available */}
              {model.confusion_matrix && (
                <div className="pt-2">
                  <p className="text-xs font-medium text-text-secondary mb-2">Confusion Matrix (Known-Class Evaluation)</p>
                  <div className="overflow-x-auto border border-surface-border rounded-lg">
                    <table className="w-full text-center text-xs font-mono">
                      <thead className="bg-surface text-text-muted border-b border-surface-border">
                        <tr>
                          <th className="py-2 px-3 text-left">Actual \ Predicted</th>
                          {model.confusion_matrix.labels.map((lbl, i) => (
                            <th key={i} className="py-2 px-3">{lbl}</th>
                          ))}
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-surface-border bg-surface-card">
                        {model.confusion_matrix.matrix.map((row, rIdx) => (
                          <tr key={rIdx}>
                            <td className="py-2 px-3 font-medium text-left text-text-primary bg-surface/40">
                              {model.confusion_matrix.labels[rIdx]}
                            </td>
                            {row.map((val, cIdx) => (
                              <td
                                key={cIdx}
                                className={`py-2 px-3 ${
                                  rIdx === cIdx ? 'bg-primary/20 text-primary font-bold' : 'text-text-muted'
                                }`}
                              >
                                {val}
                              </td>
                            ))}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}
            </Card>
          ))}
        </div>
      </div>
    </AppLayout>
  );
};
