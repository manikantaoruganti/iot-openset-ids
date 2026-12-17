import apiClient from './apiClient';
import { IS_DEMO_MODE } from '../utils/constants';

export const checkBackendHealth = async () => {
  if (IS_DEMO_MODE) {
    return { status: 'demo', connected: true, message: 'Running in Demo Mode' };
  }
  try {
    const data = await apiClient.get('/api/v1/health');
    return { status: 'ok', connected: true, data };
  } catch (error) {
    return { status: 'offline', connected: false, error: error.message };
  }
};
