const CACHE_PREFIX = 'gk_cache_'

export function getCached(key) {
  try {
    const raw = localStorage.getItem(CACHE_PREFIX + key)
    if (!raw) return null
    const { data, expires } = JSON.parse(raw)
    if (Date.now() > expires) {
      localStorage.removeItem(CACHE_PREFIX + key)
      return null
    }
    return data
  } catch {
    return null
  }
}

export function setCached(key, data, ttlMs) {
  try {
    localStorage.setItem(CACHE_PREFIX + key, JSON.stringify({
      data,
      expires: Date.now() + ttlMs
    }))
  } catch {
    // localStorage full or unavailable — silently ignore
  }
}

export function removeCached(key) {
  localStorage.removeItem(CACHE_PREFIX + key)
}

export function removeCachedPattern(prefix) {
  const fullPrefix = CACHE_PREFIX + prefix
  const keysToRemove = []
  for (let i = 0; i < localStorage.length; i++) {
    const key = localStorage.key(i)
    if (key && key.startsWith(fullPrefix)) {
      keysToRemove.push(key)
    }
  }
  keysToRemove.forEach(k => localStorage.removeItem(k))
}
