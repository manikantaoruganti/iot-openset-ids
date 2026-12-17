import apiClient from './apiClient';
import { IS_DEMO_MODE } from '../utils/constants';
import {
  DEMO_OVERVIEW,
  DEMO_ATTACK_DISTRIBUTION,
  DEMO_DETECTION_TREND,
  DEMO_ANALYSES,
} from '../mocks/demoData';

export const getAnalyticsOverview = async () => {
  if (IS_DEMO_MODE) {
    return DEMO_OVERVIEW;
  }
  const data = await apiClient.get('/api/v1/analytics/overview');
  // Transform backend response to frontend expected format
  return {
    total_flows: (data.normal_count || 0) + (data.known_attack_count || 0) + (data.potential_unknown_count || 0),
    known_attacks: data.known_attack_count || 0,
    unseen_rejected_attacks: data.potential_unknown_count || 0,
    normal_flows: data.normal_count || 0,
    analysis_runs: data.total_analyses || 0,
    last_updated: new Date().toISOString(),
  };
};

export const getAttackDistribution = async () => {
  if (IS_DEMO_MODE) {
    return DEMO_ATTACK_DISTRIBUTION;
  }
  const data = await apiClient.get('/api/v1/analytics/attacks');
  // Transform { total_known_attacks, distributions } to flat array for chart
  const colors = ['#F43F5E', '#8B5CF6', '#38BDF8', '#F59E0B', '#10B981', '#6366F1'];
  return (data.distributions || []).map((d, i) => ({
    name: d.attack_type,
    count: d.count,
    color: colors[i % colors.length],
    percentage: d.percentage,
  }));
};

export const getDetectionHistory = async () => {
  if (IS_DEMO_MODE) {
    return DEMO_DETECTION_TREND;
  }
  try {
    const data = await apiClient.get('/api/v1/analytics/history');
    // Transform { analyses, total } to trend format expected by DetectionTrendChart
    const grouped = {};
    for (const a of (data.analyses || [])) {
      const date = new Date(a.timestamp).toLocaleDateString('en-US', { weekday: 'short' });
      if (!grouped[date]) {
        grouped[date] = { date, normal: 0, known_attacks: 0, unseen_rejected: 0 };
      }
      grouped[date].normal += a.normal_flows ?? (a.prediction_category === 'normal' ? 1 : 0);
      grouped[date].known_attacks += a.known_attacks ?? (a.prediction_category === 'known_attack' ? 1 : 0);
      grouped[date].unseen_rejected += a.unseen_rejected ?? (a.prediction_category === 'potential_unknown_attack' ? 1 : 0);
    }
    return Object.values(grouped);
  } catch {
    return [];
  }
};

export const getRecentAnalyses = async () => {
  if (IS_DEMO_MODE) {
    return DEMO_ANALYSES;
  }
  try {
    const data = await apiClient.get('/api/v1/analytics/history');
    // Transform to format expected by RecentAnalysesTable
    return (data.analyses || []).map((a) => ({
      analysis_id: a.analysis_id,
      dataset_id: a.dataset_filename || a.dataset_id,
      created_at: a.timestamp,
      status: 'Completed',
      total_flows: a.total_flows ?? 0,
      known_attacks: a.known_attacks ?? (a.prediction_category === 'known_attack' ? 1 : 0),
      unseen_rejected: a.unseen_rejected ?? (a.prediction_category === 'potential_unknown_attack' ? 1 : 0),
      normal_traffic: a.normal_flows ?? (a.prediction_category === 'normal' ? 1 : 0),
      model_version: a.model_version,
    }));
  } catch {
    return [];
  }
};
