import apiClient from './apiClient';
import { IS_DEMO_MODE } from '../utils/constants';
import { DEMO_MODELS } from '../mocks/demoData';

export const getModels = async () => {
  if (IS_DEMO_MODE) {
    return DEMO_MODELS;
  }
  try {
    const res = await apiClient.get('/api/v1/models');
    if (Array.isArray(res)) {
      return res;
    }
    if (res && Array.isArray(res.items)) {
      return res.items;
    }
    return [];
  } catch {
    return [];
  }
};

export const getModelDetails = async (modelId) => {
  if (IS_DEMO_MODE) {
    return DEMO_MODELS.find((m) => m.model_id === modelId) || DEMO_MODELS[0];
  }
  return apiClient.get(`/api/v1/models/${modelId}`);
};
