// Admin API calls — wraps the /admin/* and /user/* backend endpoints.
import axios from 'axios';

const getToken = () => localStorage.getItem('QUERYBRIDGE_AUTH_TOKEN');

const adminApi = axios.create({ baseURL: 'http://127.0.0.1:5000' });

adminApi.interceptors.request.use((config) => {
  const token = getToken();
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// ─── Databases ────────────────────────────────────────────────────────────────

export const testConnection = (creds) =>
  adminApi.post('/admin/test-connection', creds).then((r) => r.data);

export const createDatabase = (data) =>
  adminApi.post('/admin/databases', data).then((r) => r.data);

export const listDatabases = () =>
  adminApi.get('/admin/databases').then((r) => r.data);

export const updateDatabase = (id, data) =>
  adminApi.put(`/admin/databases/${id}`, data).then((r) => r.data);

export const deleteDatabase = (id) =>
  adminApi.delete(`/admin/databases/${id}`).then((r) => r.data);

export const discoverSchema = (database_id) =>
  adminApi.post('/admin/discover-schema', { database_id }).then((r) => r.data);

export const saveProfile = (database_id, profile) =>
  adminApi.put(`/admin/databases/${database_id}/profile`, profile).then((r) => r.data);

export const getProfile = (database_id) =>
  adminApi.get(`/admin/databases/${database_id}/profile`).then((r) => r.data);

// ─── Users ────────────────────────────────────────────────────────────────────

export const listUsers = () =>
  adminApi.get('/admin/users').then((r) => r.data);

export const createAdminUser = (data) =>
  adminApi.post('/admin/users', data).then((r) => r.data);

export const toggleUserActive = (user_id) =>
  adminApi.patch(`/admin/users/${user_id}/toggle-active`).then((r) => r.data);

export const resetUserPassword = (user_id, password) =>
  adminApi.patch(`/admin/users/${user_id}/reset-password`, { password }).then((r) => r.data);

export const getUserDatabases = (user_id) =>
  adminApi.get(`/admin/users/${user_id}/databases`).then((r) => r.data);

export const setUserDatabases = (user_id, database_ids) =>
  adminApi.put(`/admin/users/${user_id}/databases`, { database_ids }).then((r) => r.data);

export const deleteUser = (user_id) =>
  adminApi.delete(`/admin/users/${user_id}`).then((r) => r.data);

// ─── User endpoints (normal users) ───────────────────────────────────────────

export const fetchUserDatabases = () =>
  adminApi.get('/user/databases').then((r) => r.data);

export const fetchUserHistory = (limit = 50) =>
  adminApi.get(`/user/history?limit=${limit}`).then((r) => r.data);

export const generateSql = (database_id, question) =>
  adminApi.post('/query/generate', { database_id, question }).then((r) => r.data);

export const executeSql = (database_id, question, sql, was_edited = false) =>
  adminApi.post('/query/execute', { database_id, question, sql, was_edited }).then((r) => r.data);

export const rateQuery = (history_id, rating) =>
  adminApi.patch(`/query/history/${history_id}/rating`, { rating }).then((r) => r.data);

// ─── Admin History & Promotion ────────────────────────────────────────────────

export const fetchAdminHistory = (limit = 100) =>
  adminApi.get(`/admin/history?limit=${limit}`).then((r) => r.data);

export const fetchCandidates = (database_id) =>
  adminApi.get(`/admin/databases/${database_id}/candidates`).then((r) => r.data);

export const promoteExample = (database_id, question, sql) =>
  adminApi.post(`/admin/databases/${database_id}/promote`, { question, sql }).then((r) => r.data);
