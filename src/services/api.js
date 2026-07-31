import * as mock from './mockApi.js'

const USE_MOCK = import.meta.env.VITE_USE_MOCK !== 'false'
const ENV_BASE = (import.meta.env.VITE_API_BASE || 'http://localhost:8000').replace(/\/$/, '')

const STORAGE_KEY = 'SIGNBRIDGE_API'

let resolvedBase = null
let resolvePromise = null
let lastHealth = null

function storedBase() {
  try {
    return localStorage.getItem(STORAGE_KEY)
  } catch {
    return null
  }
}

function forgetStoredBase() {
  try {
    localStorage.removeItem(STORAGE_KEY)
  } catch {
    /* private mode */
  }
}

function candidateBases() {
  const native =
    typeof window !== 'undefined' && window.SignBridgeNative?.apiBase
      ? window.SignBridgeNative.apiBase
      : null

  // When the page itself is served over the LAN, the backend is almost always
  // on the same host — this keeps working after the laptop's IP changes.
  const host = typeof window !== 'undefined' ? window.location?.hostname : null
  const sameHost =
    host && !['localhost', '127.0.0.1', ''].includes(host) ? `http://${host}:8000` : null

  const list = [
    storedBase(),
    native,
    sameHost,
    ENV_BASE,
    'http://127.0.0.1:8000',
    'http://localhost:8000',
    'http://172.20.10.2:8000',
    'http://192.168.29.69:8000',
  ]

  // Deduplicate while preserving order
  const seen = new Set()
  return list
    .filter(Boolean)
    .map((b) => String(b).replace(/\/$/, ''))
    .filter((b) => {
      if (seen.has(b)) return false
      seen.add(b)
      return true
    })
}

async function probe(base, timeoutMs = 2500) {
  const ctrl = new AbortController()
  const timer = setTimeout(() => ctrl.abort(), timeoutMs)
  try {
    const res = await fetch(`${base}/health`, { signal: ctrl.signal })
    if (!res.ok) return null
    return await res.json()
  } catch {
    return null
  } finally {
    clearTimeout(timer)
  }
}

/** Find a live backend; caches the winner. */
export async function resolveApiBase({ force = false } = {}) {
  if (USE_MOCK) return 'mock'
  if (!force && resolvedBase) return resolvedBase
  if (!force && resolvePromise) return resolvePromise

  resolvePromise = (async () => {
    const bases = candidateBases()
    // Probe every candidate at once. Probing in sequence meant a single dead
    // address (e.g. a LAN IP cached from another network) delayed discovery by
    // its full timeout and the UI reported the backend as offline.
    const results = await Promise.all(
      bases.map(async (base) => ({ base, health: await probe(base) })),
    )

    // candidateBases() is ordered by preference, and Promise.all preserves it.
    const winner = results.find((r) => r.health?.status === 'ok')
    if (winner) {
      resolvedBase = winner.base
      lastHealth = winner.health
      try {
        localStorage.setItem(STORAGE_KEY, winner.base)
      } catch {
        /* private mode */
      }
      return winner.base
    }

    // Nothing answered: drop the cached address so it cannot poison retries.
    forgetStoredBase()
    lastHealth = null
    resolvedBase = ENV_BASE
    return resolvedBase
  })()

  try {
    return await resolvePromise
  } finally {
    resolvePromise = null
  }
}

async function request(path, options) {
  const base = await resolveApiBase()
  let res
  try {
    res = await fetch(`${base}${path}`, {
      headers: { 'Content-Type': 'application/json', ...(options?.headers || {}) },
      ...options,
    })
  } catch (err) {
    // One reconnect attempt with forced rediscovery
    resolvedBase = null
    const retryBase = await resolveApiBase({ force: true })
    res = await fetch(`${retryBase}${path}`, {
      headers: { 'Content-Type': 'application/json', ...(options?.headers || {}) },
      ...options,
    })
    if (!res.ok) throw err
  }
  if (!res.ok) {
    let message = `${path} failed: ${res.status}`
    try {
      const payload = await res.json()
      message = payload?.detail?.message || payload?.detail || payload?.error || message
    } catch {
      /* response was not JSON */
    }
    throw new Error(message)
  }
  return res.json()
}

export function isMockMode() {
  return USE_MOCK
}

export function getCachedApiBase() {
  return resolvedBase || ENV_BASE
}

export async function checkHealth() {
  if (USE_MOCK) return mock.checkHealth()
  await resolveApiBase({ force: true })
  // Discovery already fetched /health, so reuse it instead of asking twice.
  if (!lastHealth) throw new Error('Backend unreachable')
  return lastHealth
}

export async function predict(hands = [], gestures = []) {
  if (USE_MOCK) return mock.predict(hands, gestures)
  return request('/predict', {
    method: 'POST',
    body: JSON.stringify({ hands, gestures }),
  })
}

export async function resetPredict() {
  if (USE_MOCK) return { status: 'ok' }
  try {
    return await request('/predict/reset', { method: 'POST', body: '{}' })
  } catch {
    return { status: 'skipped' }
  }
}

export async function buildSentence(glosses) {
  if (USE_MOCK) return mock.buildSentence(glosses)
  return request('/sentence', {
    method: 'POST',
    body: JSON.stringify({ glosses }),
  })
}

export async function describeScene(imageBase64) {
  if (USE_MOCK) return mock.describeScene(imageBase64)
  return request('/describe', {
    method: 'POST',
    body: JSON.stringify({ image_base64: imageBase64 }),
  })
}
