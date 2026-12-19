import { reactive } from 'vue'
import { accountsApi } from '@/api/accounts'
import { Role } from '@/constants'

export const sessionStore = reactive({
  user: null,
  keyCount: 0,

  get role() {
    return this.user?.role ?? null
  },

  get isAdmin() {
    return this.role === Role.ADMIN
  },

  get isManager() {
    return this.role === Role.MANAGER
  },
})

const REFRESH_INTERVAL = 8000
let lastRefresh = null
let pending = null

export async function ensureUser() {
  if (lastRefresh !== null && (!sessionStore.user || Date.now() - lastRefresh < REFRESH_INTERVAL)) {
    return sessionStore.user
  }
  return refreshUser()
}

export function refreshUser({ force = false } = {}) {
  if (pending && !force) return pending
  const request = accountsApi
    .getMe()
    .catch((e) => (e.status === 401 ? { user: null } : null))
    .then((data) => {
      // A balance change or account switch can invalidate an earlier response.
      if (pending !== request) return sessionStore.user
      pending = null
      lastRefresh = Date.now()
      if (data) {
        sessionStore.user = data.user || null
        sessionStore.keyCount = data.key_count || 0
      }
      return sessionStore.user
    })
  pending = request
  return request
}

export function setUser(user) {
  if (!user || user.id !== sessionStore.user?.id) {
    pending = null
    sessionStore.keyCount = 0
    // Login and registration omit key_count. Fetch it on the next navigation.
    lastRefresh = user ? null : Date.now()
  }
  sessionStore.user = user
}

export function canOpen(meta) {
  if (!meta.admin) return true
  return sessionStore.isAdmin || (sessionStore.isManager && Boolean(meta.staff))
}

export async function logout() {
  try {
    await accountsApi.logout()
  } catch {
    /* ignore */
  }
  setUser(null)
}
