const TOKEN_KEY = 'mp_sync_strm_token'

export function getToken() {
  return localStorage.getItem(TOKEN_KEY)
}

export function setToken(token) {
  localStorage.setItem(TOKEN_KEY, token)
}

export function clearToken() {
  localStorage.removeItem(TOKEN_KEY)
}

async function request(path, options = {}) {
  const headers = new Headers(options.headers || {})
  if (!headers.has('Content-Type') && options.body) headers.set('Content-Type', 'application/json')
  const token = getToken()
  if (token) headers.set('Authorization', `Bearer ${token}`)
  const response = await fetch(`/api${path}`, { ...options, headers })
  const text = await response.text()
  const contentType = response.headers.get('content-type') || ''
  const isJson = contentType.includes('application/json')
  const data = text ? (isJson ? JSON.parse(text) : text) : null
  if (!response.ok) {
    const message = isJson
      ? data?.detail || data?.message || `HTTP ${response.status}`
      : data || `HTTP ${response.status}`
    throw new Error(message)
  }
  return data
}

export const api = {
  login: (payload) => request('/auth/login', { method: 'POST', body: JSON.stringify(payload) }),
  me: () => request('/auth/me'),
  updateProfile: (payload) => request('/auth/profile', { method: 'PUT', body: JSON.stringify(payload) }),
  updatePassword: (payload) => request('/auth/password', { method: 'PUT', body: JSON.stringify(payload) }),
  settings: () => request('/settings'),
  saveSettings: (settings) => request('/settings', { method: 'PUT', body: JSON.stringify({ settings }) }),
  dashboard: () => request('/dashboard'),
  webhookEvents: (params = {}) => request(`/webhook-events?${new URLSearchParams(params)}`),
  webhookEvent: (id) => request(`/webhook-events/${id}`),
  reparseWebhook: (id) => request(`/webhook-events/${id}/reparse`, { method: 'POST' }),
  deleteWebhook: (id) => request(`/webhook-events/${id}`, { method: 'DELETE' }),
  bulkDeleteWebhooks: (ids) => request('/webhook-events/bulk-delete', { method: 'POST', body: JSON.stringify({ ids }) }),
  clearWebhooks: () => request('/webhook-events/clear', { method: 'POST' }),
  mediaItems: (params = {}) => request(`/media-items?${new URLSearchParams(params)}`),
  deleteMedia: (id) => request(`/media-items/${id}`, { method: 'DELETE' }),
  bulkDeleteMedia: (ids) => request('/media-items/bulk-delete', { method: 'POST', body: JSON.stringify({ ids }) }),
  clearMedia: () => request('/media-items/clear', { method: 'POST' }),
  systemStatus: () => request('/system/status'),
  testEmby: () => request('/emby/test', { method: 'POST' }),
  testTelegram: () => request('/telegram/test', { method: 'POST' })
}
