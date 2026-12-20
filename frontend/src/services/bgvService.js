// Sends or processes the API operation in `import axios from 'axios';`.
import axios from 'axios';
import { clearSession } from './session';

// Vite substitutes this at startup/build time; the fallback is the local development API.
export const API_ORIGIN = (import.meta.env.VITE_API_BASE || '').trim().replace(/\/+$/, '');
export const API_BASE_URL = `${API_ORIGIN}/api/bgv-requests`;

// Creates or updates the value declared in `const api = axios.create();`.
const api = axios.create();

// Defines the function or callback in `async function getAllPages(url, params) {`.
async function getAllPages(url, params) {
  // Checks `if (params) {` and runs the matching branch only.
  if (params) {
    // Returns ` api.get(url, { params })` to the caller.
    return api.get(url, { params });
  }

  // Creates or updates the value declared in `const limit = 200;`.
  const limit = 200;
  // Creates or updates the value declared in `const first = await api.get(url, { params: { offset: 0, limit } });`.
  const first = await api.get(url, { params: { offset: 0, limit } });
  // Creates or updates the value declared in `const firstBody = first?.data;`.
  const firstBody = first?.data;
  // Checks `if (!Array.isArray(firstBody?.data) || !Number.isFinite(firstBody.total)) {` and runs the matching branch only.
  if (!Array.isArray(firstBody?.data) || !Number.isFinite(firstBody.total)) {
    // Returns ` first` to the caller.
    return first;
  }

  // Creates or updates the value declared in `const records = [...firstBody.data];`.
  const records = [...firstBody.data];
  // Repeats the loop according to `while (records.length < firstBody.total) {`.
  while (records.length < firstBody.total) {
    // Creates or updates the value declared in `const response = await api.get(url, { params: { offset: records.length, limit } });`.
    const response = await api.get(url, { params: { offset: records.length, limit } });
    // Creates or updates the value declared in `const nextPage = response?.data?.data;`.
    const nextPage = response?.data?.data;
    // Checks `if (!Array.isArray(nextPage) || nextPage.length === 0) {` and runs the matching branch only.
    if (!Array.isArray(nextPage) || nextPage.length === 0) {
      // Stops execution and throws `throw new Error('The server returned an incomplete paginated response.');`.
      throw new Error('The server returned an incomplete paginated response.');
    }
    // Invokes `records.push(...nextPage);` and uses its result or side effect.
    records.push(...nextPage);
  }

  // Returns ` {` to the caller.
  return {
    ...first,
    data: { ...firstBody, data: records },
  };
}

// Sends or processes the API operation in `api.interceptors.request.use((config) => {`.
api.interceptors.request.use((config) => {
  // Session storage keeps the JWT scoped to the current browser tab.
  // Creates or updates the value declared in `const token = sessionStorage.getItem('bgv_token');`.
  const token = sessionStorage.getItem('bgv_token');
  // Checks `if (token) {` and runs the matching branch only.
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  // Returns ` config` to the caller.
  return config;
});

// Sends or processes the API operation in `api.interceptors.response.use(`.
api.interceptors.response.use(
  (response) => response,
  (error) => {
    // Checks `if (error.response?.status === 401) {` and runs the matching branch only.
    if (error.response?.status === 401) {
      clearSession();
      window.location.hash = '#/login';
    }
    // Returns ` Promise.reject(error)` to the caller.
    return Promise.reject(error);
  },
);

export const bgvService = {
  // Sends or processes the API operation in `login: (email, password) => axios.post(`${API_ORIGIN}/api/auth/login`, { email, password }),`.
  login: (email, password) => axios.post(`${API_ORIGIN}/api/auth/login`, { email, password }),
  clearSession,

  // Sends or processes the API operation in `createRequest: (data) => api.post(API_BASE_URL, data),`.
  createRequest: (data) => api.post(API_BASE_URL, data),

  // PUT validates a complete request, so callers merge their edits with the existing record.
  // Sends or processes the API operation in `updateRequest: (id, data) => api.put(`${API_BASE_URL}/${id}`, data),`.
  updateRequest: (id, data) => api.put(`${API_BASE_URL}/${id}`, data),

  // Sends or processes the API operation in `getRequest: (id) => api.get(`${API_BASE_URL}/${id}`),`.
  getRequest: (id) => api.get(`${API_BASE_URL}/${id}`),

  // Defines the function or callback in `getAllRequests: (params) => getAllPages(API_BASE_URL, params),`.
  getAllRequests: (params) => getAllPages(API_BASE_URL, params),

  // Defines the function or callback in `getRequestsByPsNumber: (psNumber, params) => getAllPages(`.
  getRequestsByPsNumber: (psNumber, params) => getAllPages(
    `${API_BASE_URL}/ps/${encodeURIComponent(psNumber)}`,
    params,
  ),

  // Defines the function or callback in `getHistoryByPsNumber: (psNumber, params) => getAllPages(`.
  getHistoryByPsNumber: (psNumber, params) => getAllPages(
    `${API_BASE_URL}/history/ps/${encodeURIComponent(psNumber)}`,
    params,
  ),

  // Defines the function or callback in `getHistoryByResourcePsNo: (resourcePsNo, params) => getAllPages(`.
  getHistoryByResourcePsNo: (resourcePsNo, params) => getAllPages(
    `${API_BASE_URL}/history/resource-ps/${encodeURIComponent(resourcePsNo)}`,
    params,
  ),

  // Defines the function or callback in `getHistoryByCandidateId: (candidateId, params) => getAllPages(`.
  getHistoryByCandidateId: (candidateId, params) => getAllPages(
    `${API_BASE_URL}/history/candidate/${encodeURIComponent(candidateId)}`,
    params,
  ),

  // Defines the function or callback in `searchHistory: (searchTerm, params) => getAllPages(`.
  searchHistory: (searchTerm, params) => getAllPages(
    `${API_BASE_URL}/history/search/${encodeURIComponent(searchTerm)}`,
    params,
  ),

  // Sends or processes the API operation in `getCountryGeoRegionMapping: () => api.get(`${API_BASE_URL}/config/country-georegion-mapping`),`.
  getCountryGeoRegionMapping: () => api.get(`${API_BASE_URL}/config/country-georegion-mapping`),

  // Sends or processes the API operation in `createUser: (data) => api.post(`${API_ORIGIN}/api/users`, data),`.
  createUser: (data) => api.post(`${API_ORIGIN}/api/users`, data),

  // Sends or processes the API operation in `getUsers: (params) => api.get(`${API_ORIGIN}/api/users`, { params }),`.
  getUsers: (params) => api.get(`${API_ORIGIN}/api/users`, { params }),

  // Sends or processes the API operation in `bulkUpdateStatus: (data) => api.post(`${API_BASE_URL}/bulk-status`, data),`.
  bulkUpdateStatus: (data) => api.post(`${API_BASE_URL}/bulk-status`, data),
};