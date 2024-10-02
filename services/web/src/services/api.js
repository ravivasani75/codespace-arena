import axios from 'axios';
import { API_BASE_URL, WS_BASE_URL } from '../config/constants';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const executionAPI = {
  executeCode: async (code, language, timeout = 5) => {
    const response = await api.post('/execute', {
      code,
      language,
      timeout
    });
    return response.data;
  },
  
  getSupportedLanguages: async () => {
    const response = await api.get('/languages');
    return response.data;
  }
};

export const collaborationAPI = {
  createSession: async () => {
    const response = await axios.post(`${WS_BASE_URL.replace('ws', 'http')}/sessions`);
    return response.data;
  }
};

export default api;