import { computed, onMounted, onUnmounted, reactive, ref } from 'vue'
import { noticesApi } from '@/api/notices'
import { settingsApi } from '@/api/settings'
import { sessionStore } from '@/stores'
import { toast } from '@/toast'

// One controller per bell. Dialogs can unmount without losing this user's read state.
export function useNotices() {
  const userId = sessionStore.user?.id
  const dismissedKey = `portal-notice-dismissed-versions-${userId}`
  const dismissed = ref(readStoredMap(dismissedKey))
  // Earlier clients only kept timestamps. They apply to the migrated version 1.
  const oldReadAt = readStoredAt()
  const oldReadIds = readStoredMap(`portal-notice-read-ids-${userId}`)
  let loadSequence = 0
  let changeSequence = 0
  let timer

  function isRead(notice) {
    if (notice.is_read || dismissed.value.get(notice.id) === notice.version) return true
    return notice.version === 1 && notice.updated_at <= Math.max(oldReadAt, oldReadIds.get(notice.id) || 0)
  }

  const unreadCount = computed(() => notices.items.filter((n) => !isRead(n)).length)

  const notices = reactive({
    items: [],
    loading: false,
    saving: false,
    unreadCount,
    unread: computed(() => unreadCount.value > 0),
    isRead,
    load,
    recordRead,
    markAllRead,
    create,
    update,
    remove,
  })

  // Site settings are cached for the session. Check independently so users already
  // on the page receive new notices without reloading or opening the dialog.
  async function checkLatest() {
    if (document.hidden) return
    try {
      const latest = (await settingsApi.getStatus()).notice_latest_at || 0
      const loaded = notices.items.reduce((at, n) => Math.max(at, n.updated_at), 0)
      if (latest !== loaded) await load(true)
    } catch {
      // A background failure keeps the current badge; retry on the next check.
    }
  }

  onMounted(() => {
    load(true)
    timer = setInterval(checkLatest, 30000)
    document.addEventListener('visibilitychange', checkLatest)
  })
  onUnmounted(() => {
    clearInterval(timer)
    document.removeEventListener('visibilitychange', checkLatest)
  })

  async function load(background = false) {
    const sequence = ++loadSequence
    const changes = changeSequence
    if (!background) notices.loading = true
    try {
      const { items } = await noticesApi.listNotices()
      if (sequence !== loadSequence) return
      if (changes !== changeSequence) return load(background)
      notices.items = items
    } catch (e) {
      if (!background) toast.error(e.message)
    } finally {
      if (sequence === loadSequence) notices.loading = false
    }
  }

  async function recordRead(notice) {
    const result = await noticesApi.recordNoticeRead(notice.id, notice.version)
    changeSequence++
    const item = notices.items.find((n) => n.id === notice.id && n.version === notice.version)
    if (item) item.is_read = true
    return result
  }

  function markAllRead() {
    dismissed.value = new Map(notices.items.map((n) => [n.id, n.version]))
    try {
      localStorage.setItem(dismissedKey, JSON.stringify([...dismissed.value]))
    } catch {
      /* Storage may be unavailable; keep the in-memory read state. */
    }
  }

  async function create(content) {
    if (notices.saving) return null
    notices.saving = true
    try {
      const { notice } = await noticesApi.adminCreateNotice({ content })
      changeSequence++
      notices.items = [notice, ...notices.items]
      toast.success('通知已发布')
      return notice
    } catch (e) {
      toast.error(e.message)
      return null
    } finally {
      notices.saving = false
    }
  }

  async function update(id, content) {
    if (notices.saving) return null
    notices.saving = true
    try {
      const { notice } = await noticesApi.adminUpdateNotice(id, { content })
      changeSequence++
      notices.items = notices.items.map((item) => (item.id === notice.id ? notice : item))
      toast.success('通知已更新')
      return notice
    } catch (e) {
      toast.error(e.message)
      return null
    } finally {
      notices.saving = false
    }
  }

  async function remove(id) {
    if (notices.saving) return false
    notices.saving = true
    try {
      await noticesApi.adminDeleteNotice(id)
      changeSequence++
      notices.items = notices.items.filter((item) => item.id !== id)
      toast.success('通知已删除')
      return true
    } catch (e) {
      toast.error(e.message)
      return false
    } finally {
      notices.saving = false
    }
  }

  function readStoredAt() {
    try {
      return Number(localStorage.getItem(`portal-notice-read-${userId}`)) || 0
    } catch {
      return 0
    }
  }

  function readStoredMap(key) {
    try {
      const parsed = JSON.parse(localStorage.getItem(key) || '[]')
      return new Map(Array.isArray(parsed) ? parsed.filter(Array.isArray) : [])
    } catch {
      return new Map()
    }
  }

  return notices
}
