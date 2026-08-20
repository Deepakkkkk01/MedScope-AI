import axios from 'axios';

const API_BASE = '/api';

export const searchBiomedicalEvidence = async (searchParams) => {
  const response = await axios.post(`${API_BASE}/search`, searchParams);
  return response.data;
};

export const getPaperByPmid = async (pmid) => {
  const response = await axios.get(`${API_BASE}/paper/${pmid}`);
  return response.data;
};

export const getSampleQueries = async () => {
  const response = await axios.get(`${API_BASE}/sample-queries`);
  return response.data;
};

export const checkHealth = async () => {
  const response = await axios.get(`${API_BASE}/health`);
  return response.data;
};
