import axios from 'axios'

// ============================================================
// Hermes - API Utility
// All calls go through Vite proxy: /api -> http://localhost:8000
// ============================================================

const api = axios.create({
  baseURL: '/api',
  timeout: 60000,
})

// ── Auth ─────────────────────────────────────────────────────
export const authAPI = {
  getStatus:       () => api.get('/auth/status'),
  startDeviceCode: () => api.get('/auth/devicecode/start'),
  pollDeviceCode:  () => api.get('/auth/devicecode/poll'),
  logout:          () => api.post('/auth/logout'),
}

// ── Emails ───────────────────────────────────────────────────
export const emailsAPI = {
  getAll:   (params = {}) => api.get('/emails/', { params }),
  getOne:   (id)          => api.get(`/emails/${id}`),
  getStats: ()            => api.get('/emails/stats/summary'),
  sync:     (folder = 'inbox', limit = 50) =>
              api.get('/emails/sync', { params: { folder, limit } }),
  hxSync:   (limit = 3078) =>
              api.get('/emails/hxsync', { params: { limit } }),
  hxStatus: () => api.get('/emails/hxsync/status'),
  analyze:  (batch_size = 50) =>
              api.get('/emails/analyze', { params: { batch_size } }),
  getThreads: (params = {}) => api.get('/emails/threads', { params }),
}


// -- Search
export const searchAPI = {
  semantic: (q, params = {}) => api.get('/search/semantic', { params: { q, ...params } }),
  index:    (batch_size = 200) => api.get('/search/index', { params: { batch_size } }),
  status:   () => api.get('/search/status'),
}

// ── Analysis ─────────────────────────────────────────────────
export const analysisAPI = {
  analyze:            (id) => api.post(`/analysis/${id}/analyze`),
  getDigest:          ()   => api.get('/analysis/digest'),
  getReplySuggestion: (id) => api.get(`/analysis/${id}/reply-suggestion`),
}

export default api
