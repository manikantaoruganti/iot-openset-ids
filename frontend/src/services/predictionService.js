import apiClient from './apiClient';
import { IS_DEMO_MODE } from '../utils/constants';
import { DEMO_PREDICTIONS, DEMO_ANALYSES } from '../mocks/demoData';

export const analyzeDataset = async (datasetId, options = {}) => {
  if (IS_DEMO_MODE) {
    await new Promise((resolve) => setTimeout(resolve, 1500));
    const newAnalysis = {
      analysis_id: `anl-${Math.random().toString(36).substring(2, 9)}`,
      dataset_id: datasetId,
      created_at: new Date().toISOString(),
      status: 'Completed',
      total_flows: 25000,
      known_attacks: 1850,
      unseen_rejected: 320,
      normal_traffic: 22830,
      model_version: '1.0-Demo',
    };
    DEMO_ANALYSES.unshift(newAnalysis);
    return {
      analysis_id: newAnalysis.analysis_id,
      summary: newAnalysis,
      predictions: DEMO_PREDICTIONS,
    };
  }

  const res = await apiClient.post('/api/v1/predictions/analyze', {
    dataset_id: datasetId,
    ...options,
  });

  const analysisId = res.analysis_id;
  if (!analysisId) {
    throw new Error(res.message || 'Analysis initiation failed');
  }

  // Fetch results for the completed analysis
  return getAnalysisResult(analysisId);
};

export const getAnalysisResult = async (analysisId) => {
  if (!analysisId) {
    return {
      summary: null,
      predictions: [],
    };
  }

  if (IS_DEMO_MODE) {
    const analysis = DEMO_ANALYSES.find((a) => a.analysis_id === analysisId) || DEMO_ANALYSES[0];
    return {
      summary: analysis,
      predictions: DEMO_PREDICTIONS,
    };
  }

  try {
    const data = await apiClient.get(`/api/v1/predictions/${analysisId}`);
    const summary = data.prediction_summary || {};
    return {
      analysis_id: data.analysis_id,
      summary: {
        total_flows: summary.total_samples || (summary.normal_count || 0) + (summary.known_attack_count || 0) + (summary.potential_unknown_count || 0),
        known_attacks: summary.known_attack_count || 0,
        unseen_rejected: summary.potential_unknown_count || 0,
        normal_traffic: summary.normal_count || 0,
        model_version: data.model_info?.version || '1.0',
        attacks: summary.attacks || {},
      },
      predictions: data.predictions || [],
    };
  } catch (err) {
    return {
      analysis_id: analysisId,
      summary: null,
      predictions: [],
      error: err.message,
    };
  }
};

export const getAnalysisFlows = async (analysisId, params = {}) => {
  if (IS_DEMO_MODE) {
    return { items: DEMO_PREDICTIONS, total: DEMO_PREDICTIONS.length };
  }
  return apiClient.get(`/api/v1/predictions/${analysisId}/flows`, { params });
};
