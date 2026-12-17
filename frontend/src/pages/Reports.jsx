import React from 'react';
import { AppLayout } from '../components/layout/AppLayout';
import { PageHeader } from '../components/layout/PageHeader';
import { Card } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { useApi } from '../hooks/useApi';
import { getReports, getReportDetails } from '../services/reportService';
import { formatDate, formatNumber } from '../utils/formatters';
import { Download, FileText } from 'lucide-react';

export const Reports = () => {
  const { data: reports, loading } = useApi(getReports);

  const handleDownloadReport = async (report) => {
    try {
      const fullReport = report.analysis_id ? await getReportDetails(report.analysis_id) : report;
      const content = JSON.stringify(fullReport, null, 2);
      const blob = new Blob([content], { type: 'application/json' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `report_${report.analysis_id || report.report_id}.json`;
      a.click();
    } catch {
      const content = JSON.stringify(report, null, 2);
      const blob = new Blob([content], { type: 'application/json' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `report_${report.report_id}.json`;
      a.click();
    }
  };

  return (
    <AppLayout>
      <div className="space-y-6">
        <PageHeader
          title="Analysis Security Reports"
          description="Export intrusion detection inference summaries and open-set rejection diagnostics."
        />

        <div className="space-y-4">
          {(reports || []).map((report) => (
            <Card key={report.report_id} className="p-5">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                <div className="flex items-start gap-3">
                  <div className="p-2.5 rounded-lg bg-surface border border-surface-border text-primary">
                    <FileText className="w-5 h-5" />
                  </div>
                  <div>
                    <div className="flex items-center gap-2">
                      <h3 className="text-sm font-bold text-text-primary font-mono">{report.report_id}</h3>
                      <span className="text-xs px-2 py-0.5 rounded bg-surface border border-surface-border font-mono text-text-muted">
                        {report.model_version}
                      </span>
                    </div>
                    <p className="text-xs text-text-muted mt-0.5 font-mono">
                      Dataset: {report.dataset_name} • Generated: {formatDate(report.created_at)}
                    </p>
                    <p className="text-xs text-text-secondary mt-2 max-w-2xl leading-relaxed">
                      {report.summary}
                    </p>
                  </div>
                </div>

                <div className="flex items-center gap-3">
                  <div className="text-right font-mono text-xs hidden sm:block">
                    <span className="block text-text-muted text-[10px]">ANOMALOUS FLOWS</span>
                    <span className="text-accent-rose font-bold">{formatNumber(report.anomalous_flows)}</span>
                  </div>
                  <Button
                    variant="outline"
                    size="sm"
                    icon={Download}
                    onClick={() => handleDownloadReport(report)}
                  >
                    Export Report
                  </Button>
                </div>
              </div>
            </Card>
          ))}
        </div>
      </div>
    </AppLayout>
  );
};
