import apiClient from './apiClient';
import { IS_DEMO_MODE } from '../utils/constants';
import { DEMO_DATASETS } from '../mocks/demoData';

export const uploadDataset = async (file, onUploadProgress) => {
  if (IS_DEMO_MODE) {
    // Simulate upload delay
    await new Promise((resolve) => setTimeout(resolve, 1200));
    const newDataset = {
      dataset_id: `ds-${Date.now().toString(36)}.csv`,
      filename: file.name,
      uploaded_at: new Date().toISOString(),
      row_count: Math.floor(Math.random() * 20000) + 5000,
      col_count: 42,
      file_size: file.size,
      status: 'Validated',
    };
    DEMO_DATASETS.unshift(newDataset);
    return { success: true, dataset: newDataset, message: 'Dataset uploaded and validated successfully (Demo).' };
  }

  const formData = new FormData();
  formData.append('file', file);

  return apiClient.post('/api/v1/datasets/upload', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
    onUploadProgress: (progressEvent) => {
      if (onUploadProgress && progressEvent.total) {
        const percentCompleted = Math.round((progressEvent.loaded * 100) / progressEvent.total);
        onUploadProgress(percentCompleted);
      }
    },
  });
};

export const getDatasets = async () => {
  if (IS_DEMO_MODE) {
    return DEMO_DATASETS;
  }
  const res = await apiClient.get('/api/v1/datasets');
  if (Array.isArray(res)) {
    return res;
  }
  if (res && Array.isArray(res.items)) {
    return res.items;
  }
  return [];
};

export const registerLocalDataset = async (filename, splitName = 'test') => {
  if (IS_DEMO_MODE) {
    return { dataset_id: 'demo-local', filename, row_count: 5000 };
  }
  return apiClient.post('/api/v1/datasets/register-local', {
    filename,
    split_name: splitName,
  });
};
