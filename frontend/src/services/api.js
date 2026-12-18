import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api';

const client = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Response interceptor for error handling
client.interceptors.response.use(
  (response) => response.data,
  (error) => {
    const message =
      error.response?.data?.message ||
      error.response?.data?.detail ||
      error.message ||
      'An unexpected network error occurred';
    return Promise.reject(new Error(message));
  }
);

export const api = {
  // Health & Dashboard
  getHealth: () => client.get('/health'),
  getDashboard: () => client.get('/dashboard'),

  // Datasets
  getDatasets: () => client.get('/datasets'),
  getDataset: (id) => client.get(`/datasets/${id}`),
  previewDataset: (id, limit = 15) => client.get(`/datasets/${id}/preview?limit=${limit}`),
  getDatasetStatistics: (id) => client.get(`/datasets/${id}/statistics`),
  uploadDataset: (formData) =>
    client.post('/datasets/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    }),
  cleanDataset: (id, options) => client.post(`/datasets/${id}/clean`, options),
  mapDatasetLabels: (id, options) => client.post(`/datasets/${id}/map-labels`, options),

  // Models
  trainModel: (data) => client.post('/models/train', data),
  getModels: () => client.get('/models'),
  getModel: (id) => client.get(`/models/${id}`),
  getModelEvaluation: (id) => client.get(`/models/${id}/evaluation`),
  getModelFeatureImportance: (id) => client.get(`/models/${id}/feature-importance`),
  getModelSchema: (id) => client.get(`/models/${id}/schema`),
  compareModels: () => client.get('/compare-models'),

  // Predictions
  predict: (data) => client.post('/predict', data),
  getPredictions: (params) => client.get('/predictions', { params }),
  getPrediction: (id) => client.get(`/predictions/${id}`),
  deletePrediction: (id) => client.delete(`/predictions/${id}`),
  exportPredictionsUrl: `${API_BASE_URL}/predictions/export/csv`,
};

export default api;
