import React from 'react';
import { AppLayout } from '../components/layout/AppLayout';
import { PageHeader } from '../components/layout/PageHeader';
import { MetricCard } from '../components/dashboard/MetricCard';
import { AttackDistributionChart } from '../components/dashboard/AttackDistributionChart';
import { DetectionTrendChart } from '../components/dashboard/DetectionTrendChart';
import { RecentAnalysesTable } from '../components/dashboard/RecentAnalysesTable';
import { ThreatSummary } from '../components/dashboard/ThreatSummary';
import { LoadingState } from '../components/feedback/LoadingState';
import { ErrorState } from '../components/feedback/ErrorState';
import { useApi } from '../hooks/useApi';
import {
  getAnalyticsOverview,
  getAttackDistribution,
  getDetectionHistory,
  getRecentAnalyses,
} from '../services/analyticsService';
import { formatNumber } from '../utils/formatters';
import { Button } from '../components/ui/Button';
import { Upload, Activity, ShieldAlert, Cpu, Radio } from 'lucide-react';
import { useNavigate } from 'react-router-dom';

export const Overview = () => {
  const navigate = useNavigate();

  const { data: overview, loading: loadingOverview, error: errorOverview, execute: refetchOverview } = useApi(getAnalyticsOverview);
  const { data: attackData, loading: loadingAttacks } = useApi(getAttackDistribution);
  const { data: trendData, loading: loadingTrends } = useApi(getDetectionHistory);
  const { data: recentAnalyses, loading: loadingAnalyses } = useApi(getRecentAnalyses);

  if (loadingOverview || loadingAttacks || loadingTrends || loadingAnalyses) {
    return (
      <AppLayout>
        <LoadingState message="Connecting to IoT Sentinel AI telemetry engine..." />
      </AppLayout>
    );
  }

  if (errorOverview) {
    return (
      <AppLayout>
        <ErrorState
          title="Backend Service Unavailable"
          message={errorOverview}
          onRetry={refetchOverview}
        />
      </AppLayout>
    );
  }

  return (
    <AppLayout>
      <div className="space-y-6">
        <PageHeader
          title="Security Operations Dashboard"
          description="Open-set IoT intrusion detection using PyTorch MLP confidence and autoencoder anomaly scoring."
          actions={
            <Button
              variant="accent"
              icon={Upload}
              onClick={() => navigate('/datasets/upload')}
            >
              Analyze New CSV Dataset
            </Button>
          }
        />

        {/* Threat Alert Component */}
        <ThreatSummary unseenCount={overview?.unseen_rejected_attacks ?? 0} />

        {/* Top Key Metrics */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <MetricCard
            title="Total Analyzed Flows"
            value={formatNumber(overview?.total_flows)}
            subtitle="Extracted network vectors"
            icon={Radio}
            color="primary"
          />
          <MetricCard
            title="Known Attack Detections"
            value={formatNumber(overview?.known_attacks)}
            subtitle="In-distribution malware / DoS"
            icon={ShieldAlert}
            color="rose"
          />
          <MetricCard
            title="Unseen Attack Rejections"
            value={formatNumber(overview?.unseen_rejected_attacks)}
            subtitle="Confidence + AE bounded"
            icon={Activity}
            color="amber"
          />
          <MetricCard
            title="Completed Analysis Runs"
            value={formatNumber(overview?.analysis_runs)}
            subtitle="Active dataset evaluations"
            icon={Cpu}
            color="cyan"
          />
        </div>

        {/* Charts Grid */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <AttackDistributionChart data={attackData || []} />
          <DetectionTrendChart data={trendData || []} />
        </div>

        {/* Recent Analyses Table */}
        <RecentAnalysesTable analyses={recentAnalyses || []} />
      </div>
    </AppLayout>
  );
};
