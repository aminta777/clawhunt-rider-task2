// API client for the ClawHunt task 2/5 MVP backend (mock task 1/3/5).
// Base URL from VITE_API_BASE_URL (default http://localhost:8000).
// Job-seeker auth is the session token (X-Session-Token header).
// Throws an Error with .status on HTTP failure; network failures throw
// TypeError (fetch) — callers treat that as "offline" and retry.

const BASE = (import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000').replace(/\/$/, '')

export async function api(path, { method = 'GET', body, token } = {}) {
  const headers = { 'Content-Type': 'application/json' }
  if (token) headers['X-Session-Token'] = token
  const res = await fetch(`${BASE}${path}`, {
    method,
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
  })
  let data = null
  try {
    data = await res.json()
  } catch {
    data = null
  }
  if (!res.ok) {
    const err = new Error((data && data.message) || `HTTP ${res.status}`)
    err.status = res.status
    err.code = data && data.code
    throw err
  }
  return data
}

export const createSession = (sourceChannel) =>
  api('/api/v1/agent/sessions', { method: 'POST', body: { source_channel: sourceChannel } })

export const getSession = (sessionId) => api(`/api/v1/agent/sessions/${sessionId}`)

export const sendMessage = (sessionId, text) =>
  api(`/api/v1/agent/sessions/${sessionId}/messages`, { method: 'POST', body: { text } })

export const requestHandoff = (sessionId) =>
  api(`/api/v1/agent/sessions/${sessionId}/handoff`, { method: 'POST', body: {} })

export const getConsentCurrent = () => api('/api/v1/consent/current')

export const submitConsent = (sessionId, version, accepted) =>
  api('/api/v1/consent', { method: 'POST', body: { session_id: sessionId, version, accepted } })

export const askPolicy = (q) => api(`/api/v1/policy/answer?q=${encodeURIComponent(q)}`)

export const listStations = (lat, lng) =>
  api(`/api/v1/stations?lat=${lat}&lng=${lng}`)

export const createBooking = (sessionId, stationId, slotStart) =>
  api('/api/v1/bookings', { method: 'POST', body: { session_id: sessionId, station_id: stationId, slot_start: slotStart } })

export const getBooking = (bookingId) => api(`/api/v1/bookings/${bookingId}`)

export const updateBooking = (bookingId, patch) =>
  api(`/api/v1/bookings/${bookingId}`, { method: 'PATCH', body: patch })

export const viewMe = (token) => api('/api/v1/me', { token })

export const correctMe = (token, patch) =>
  api('/api/v1/me', { method: 'PATCH', body: patch, token })

export const exportMe = (token) => api('/api/v1/me/export', { token })

export const withdrawMe = (token) =>
  api('/api/v1/me/withdraw', { method: 'POST', body: {}, token })
