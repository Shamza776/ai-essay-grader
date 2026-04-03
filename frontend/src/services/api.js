import axios from 'axios';

const API_BASE_URL = 'http://127.0.0.1:8000/api';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Add token to requests if it exists
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Handle token expiration
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('token');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

export const auth = {
  login: (username, password) => 
    api.post('/auth/login', `username=${username}&password=${password}`, {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' }
    }),
  register: (userData) => api.post('/auth/register', userData),
  getMe: () => api.get('/users/me'),
};

export const rubrics = {
  getAll: () => api.get('/rubrics/'),
  getOne: (id) => api.get(`/rubrics/${id}`),
  create: (data) => api.post('/rubrics/', data),
  update: (id, data) => api.put(`/rubrics/${id}`, data),
  delete: (id) => api.delete(`/rubrics/${id}`),
};

// export const essays = {
//   getAll: () => api.get('/essays/'),
//   getOne: (id) => api.get(`/essays/${id}`),
//   upload: (file, rubricId) => {
//     const formData = new FormData();
//     formData.append('file', file);
//     formData.append('rubric_id', rubricId);
//     return api.post('/essays/upload', formData, {
//       headers: { 'Content-Type': 'multipart/form-data' },
//     });
//   },
//   process: (id) => api.post(`/essays/${id}/process`),
//   delete: (id) => api.delete(`/essays/${id}`),
//   export: (format = 'csv', status = null) => {
//     let url = `/essays/export?format=${format}`;
//     if (status) url += `&status=${status}`;
//     return api.get(url, { responseType: 'blob' });
//   },
//   batchExport: (essayIds, format = 'csv') => 
//     api.post(`/essays/batch/export?format=${format}`, essayIds, { responseType: 'blob' }),
// };
export const essays = {
  getAll: () => api.get('/essays/'),
  getOne: (id) => api.get(`/essays/${id}`),
  upload: (file, rubricId) => {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('rubric_id', rubricId);
    return api.post('/essays/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },
  process: (id) => api.post(`/essays/${id}/process`),
  delete: (id) => api.delete(`/essays/${id}`),
  export: (format = 'csv', status = null) => {
    let url = `/essays/export-data?file_format=${format}`;  // Changed endpoint
    if (status) url += `&status_filter=${status}`;  // Changed parameter name
    return api.get(url, { responseType: 'blob' });
  },
  batchExport: (essayIds, format = 'csv') => 
    api.post(`/essays/batch/export?format=${format}`, essayIds, { responseType: 'blob' }),
};

export const batch = {
  create: (essayIds, rubricId) => 
    api.post('/batch/process', { essay_ids: essayIds, rubric_id: rubricId }),
  getJobs: () => api.get('/batch/jobs'),
  getJobStatus: (jobId) => api.get(`/batch/jobs/${jobId}/status`),
  getJob: (jobId) => api.get(`/batch/jobs/${jobId}`),
};

export const analytics = {
  getSummary: (days = 30) => api.get(`/analytics/summary?days=${days}`),
  getRubricStats: (rubricId) => api.get(`/analytics/rubric/${rubricId}`),
  getTrends: (weeks = 12) => api.get(`/analytics/trends?weeks=${weeks}`),
};

export default api;