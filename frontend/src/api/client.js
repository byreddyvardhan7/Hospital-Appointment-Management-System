import axios from 'axios';

const baseURL = import.meta.env.VITE_API_BASE_URL || '';

const api = axios.create({
  baseURL,
  headers: {
    'Content-Type': 'application/json',
  },
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('carepulse_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401 && localStorage.getItem('carepulse_token')) {
      const path = error.config?.url || '';
      if (!path.includes('/api/auth/login')) {
        localStorage.removeItem('carepulse_token');
        localStorage.removeItem('carepulse_user');
        window.dispatchEvent(new Event('carepulse:unauthorized'));
      }
    }
    return Promise.reject(error);
  }
);

export function getErrorMessage(err, fallback = 'Something went wrong. Please try again.') {
  return err?.response?.data?.detail || err?.message || fallback;
}

export default api;
