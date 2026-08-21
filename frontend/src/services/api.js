import axios from 'axios';

const api = axios.create({
  baseURL: '/api',
  timeout: 90000 // 90 seconds for deep multi-stage PubMed & MedCPT inference
});

export const searchBiomedicalEvidence = async (searchParams) => {
  try {
    const response = await api.post('/search', searchParams);
    return response.data;
  } catch (error) {
    const detail = error.response?.data?.detail || error.message || 'Error occurred during evidence search';
    const err = new Error(detail);
    err.status = error.response?.status;
    err.detail = detail;
    throw err;
  }
};

export const getPaperByPmid = async (pmid) => {
  const response = await api.get(`/paper/${pmid}`);
  return response.data;
};

export const getSampleQueries = async () => {
  const response = await api.get('/sample-queries');
  return response.data;
};

export const checkHealth = async () => {
  const response = await api.get('/health');
  return response.data;
};

