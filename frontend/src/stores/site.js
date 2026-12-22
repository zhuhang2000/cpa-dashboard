import { reactive } from 'vue'
import { settingsApi } from '@/api/settings'

export const siteStore = reactive({
  status: null, // site info from /api/status
  get siteName() {
    return this.status?.site_name || 'API 控制台'
  },
  get apiBase() {
    return (this.status?.public_api_base || '').trim().replace(/\/+$/, '')
  },
  get shopUrl() {
    const url = (this.status?.redeem_shop_url ?? 'https://wzyp.cn/shop/TYQVB48P').trim()
    return /^https?:\/\//i.test(url) ? url : ''
  },
  get events() {
    return this.status?.checkin?.events || []
  },
  get activeEvents() {
    return this.events.filter((event) => event.active)
  },
  get christmasInvite() {
    return this.events.find((event) => event.theme === 'christmas')?.special_invite
  },
})

let statusPromise = null
let rollover
export function ensureStatus() {
  if (siteStore.status) return Promise.resolve(siteStore.status)
  return refreshStatus()
}

export function refreshStatus() {
  if (!statusPromise) {
    clearTimeout(rollover)
    statusPromise = settingsApi
      .getStatus()
      .then((data) => {
        siteStore.status = data
        // Use the site's midnight even when the browser is in a different timezone.
        const schedule = data.checkin
        if (schedule?.events.some((event) => event.ends_on >= schedule.today)) {
          rollover = setTimeout(refreshStatus, schedule.next_day_in_ms + 100)
        }
        return data
      })
      .catch(() => {
        rollover = setTimeout(refreshStatus, 60000)
        siteStore.status ??= {
          site_name: 'API 控制台',
          currency_symbol: '$',
          allow_register: true,
          credit_ratio: 1,
        }
        return siteStore.status
      })
      .finally(() => {
        statusPromise = null
      })
  }
  return statusPromise
}
