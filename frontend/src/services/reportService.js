import apiClient from './apiClient';
import { IS_DEMO_MODE } from '../utils/constants';
import { DEMO_REPORTS } from '../mocks/demoData';

export const getReports = async () => {
  if (IS_DEMO_MODE) {
    return DEMO_REPORTS;
  }
  try {
    const data = await apiClient.get('/api/v1/analytics/history');
    const analyses = data.analyses || [];
    return analyses.map((a) => {
      const anomalous = (a.known_attacks || 0) + (a.unseen_rejected || 0);
      return {
        report_id: `rep-${a.analysis_id}`,
        analysis_id: a.analysis_id,
        dataset_name: a.dataset_filename || a.dataset_id,
        model_version: a.model_version || '1.0',
        created_at: a.timestamp,
        anomalous_flows: anomalous,
        summary: `Open-set intrusion evaluation on ${a.dataset_filename || a.dataset_id}. Detected ${a.known_attacks || 0} known attacks and rejected ${a.unseen_rejected || 0} potential unknown flows out of ${a.total_flows || 0} total flows.`,
      };
    });
  } catch {
    return [];
  }
};

export const getReportDetails = async (analysisId) => {
  if (IS_DEMO_MODE) {
    return DEMO_REPORTS.find((r) => r.analysis_id === analysisId) || DEMO_REPORTS[0];
  }
  return apiClient.get(`/api/v1/reports/${analysisId}`);
};
