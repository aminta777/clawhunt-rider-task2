// Local persistence for the H5 session: survives reloads and network
// drops. On reconnect the app re-fetches the server session state and
// merges it over the local copy (server wins for progress/slots).
// Withdrawal wipes everything (see clearAll).

const KEY = 'clawhunt-task2-state-v1'

export function loadState() {
  try {
    const raw = localStorage.getItem(KEY)
    return raw ? JSON.parse(raw) : null
  } catch {
    return null
  }
}

export function saveState(state) {
  try {
    localStorage.setItem(KEY, JSON.stringify(state))
  } catch {
    // Storage full / private mode: session still works in-memory.
  }
}

export function clearAll() {
  try {
    localStorage.removeItem(KEY)
  } catch {
    // ignore
  }
  try {
    sessionStorage.clear()
  } catch {
    // ignore
  }
}

// Merge server session state over the local copy after a reconnect.
export function mergeServerState(local, server) {
  return {
    ...(local || {}),
    sessionId: server.session_id,
    progress: server.progress,
    slots: server.slots,
    messages: server.messages,
    screen: (local && local.screen) || 'chat',
  }
}
