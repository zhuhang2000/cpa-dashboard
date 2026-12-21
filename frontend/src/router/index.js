import { createRouter, createWebHistory, START_LOCATION } from 'vue-router'
import { setUnauthorizedHandler } from '@/api/http'
import { canOpen, ensureStatus, ensureUser, setUser, siteStore, sessionStore } from '@/stores'
import { isChristmasInvite } from '@/utils/format'
import { routes } from './routes'

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior: () => ({ top: 0 }),
})

function firstEventVisit(userId) {
  const [event] = siteStore.activeEvents
  if (!event) return false
  const { today } = siteStore.status.checkin
  const key = `portal-${event.theme}-visit-${userId}`
  try {
    if (localStorage.getItem(key) === today) return false
    localStorage.setItem(key, today)
    return true
  } catch {
    // Avoid redirecting on every refresh when storage is unavailable.
    return false
  }
}

router.beforeEach(async (to, from) => {
  await ensureStatus()
  if (to.path === '/register' && isChristmasInvite(to.query.invite)) {
    return { path: '/register/christmas', query: to.query, replace: true }
  }
  const needsAuth = to.matched.some((r) => r.meta.auth)
  if (needsAuth || to.meta.guest) await ensureUser()
  if (needsAuth && !sessionStore.user) return '/login'
  if (to.meta.guest && sessionStore.user) return { path: '/' }
  if (needsAuth && (from === START_LOCATION || from.meta.guest)) {
    const firstVisit = firstEventVisit(sessionStore.user.id)
    if (firstVisit && to.path !== '/') return { path: '/', replace: true }
  }
  if (!canOpen(to.meta)) return { path: sessionStore.isManager ? '/admin/users' : '/' }
  return true
})

router.afterEach((to) => {
  const site = siteStore.siteName
  document.title = to.meta.title ? `${to.meta.title} · ${site}` : site
})

// Session expired mid-use: drop the user and go to the login page.
setUnauthorizedHandler(() => {
  if (!sessionStore.user) return
  setUser(null)
  if (!router.currentRoute.value.meta.guest) router.replace('/login')
})

export default router
