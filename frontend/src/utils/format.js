import { siteStore } from '@/stores'

export function isChristmasInvite(code) {
  const prefix = siteStore.christmasInvite?.prefix
  return !!prefix && typeof code === 'string' && code.trim().toUpperCase().startsWith(`${prefix}-`)
}

export function inviteLink(code) {
  return `${window.location.origin}/register?invite=${encodeURIComponent(code)}`
}

export function currency() {
  return siteStore.status?.currency_symbol || '$'
}

function fixed(value, min, max) {
  return Number(value).toLocaleString('zh-CN', {
    minimumFractionDigits: min,
    maximumFractionDigits: max,
  })
}

// Balances and costs: 2 decimals normally, up to 4 for sub-unit amounts.
export function money(value, { sign = false } = {}) {
  const v = Number(value) || 0
  const abs = Math.abs(v)
  const digits = abs !== 0 && abs < 1 ? 4 : 2
  const prefix = v < 0 ? '-' : sign && v > 0 ? '+' : ''
  return `${prefix}${currency()}${fixed(abs, 2, digits)}`
}

// Token prices: 2–4 decimals; values under 0.1 keep 4 significant digits so per-1K prices never round to 0.
export function price(value) {
  if (value === null || value === undefined) return '—'
  const v = Number(value)
  if (v !== 0 && Math.abs(v) < 0.1) {
    return `${currency()}${v.toLocaleString('zh-CN', { maximumSignificantDigits: 4 })}`
  }
  return `${currency()}${fixed(v, 2, 4)}`
}

// A billed share of the official price in 折: 0.8 → 8 折, 0.85 → 8.5 折.
export function discount(ratio) {
  return `${Number((ratio * 10).toFixed(2))} 折`
}

export function num(value) {
  return (Number(value) || 0).toLocaleString('zh-CN')
}

export function tokens(value) {
  const v = Number(value) || 0
  if (v < 1000) return String(v)
  if (v < 1e6) return `${(v / 1e3).toFixed(v < 1e4 ? 2 : 1)}K`
  if (v < 1e9) return `${(v / 1e6).toFixed(2)}M`
  return `${(v / 1e9).toFixed(2)}B`
}

const pad = (n) => String(n).padStart(2, '0')

export function dateTime(ms, { seconds = false } = {}) {
  if (!ms) return '—'
  const d = new Date(ms)
  const base = `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
  return seconds ? `${base}:${pad(d.getSeconds())}` : base
}

export function date(ms) {
  if (!ms) return '—'
  const d = new Date(ms)
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
}

export function relative(ms) {
  if (!ms) return '从未'
  const diff = Date.now() - ms
  if (diff < 60e3) return '刚刚'
  if (diff < 3600e3) return `${Math.floor(diff / 60e3)} 分钟前`
  if (diff < 86400e3) return `${Math.floor(diff / 3600e3)} 小时前`
  if (diff < 30 * 86400e3) return `${Math.floor(diff / 86400e3)} 天前`
  return date(ms)
}

export function duration(ms) {
  if (ms === null || ms === undefined) return '—'
  if (ms < 1000) return `${ms}ms`
  return `${(ms / 1000).toFixed(ms < 10000 ? 2 : 1)}s`
}

// yyyy-mm-dd (local) <-> epoch ms at local midnight
export function toInputDate(ms) {
  const d = new Date(ms)
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
}

export function fromInputDate(value, endOfDay = false) {
  if (!value) return null
  const [y, m, d] = value.split('-').map(Number)
  const dt = new Date(y, m - 1, d)
  if (endOfDay) dt.setDate(dt.getDate() + 1)
  return dt.getTime()
}

// { start, end } epoch ms of a preset date range in local time, `end` exclusive; null leaves a side
// open ('all'). 'custom' covers the two yyyy-mm-dd inputs, both days included.
export function rangeBounds(range, customStart, customEnd) {
  const today = new Date()
  today.setHours(0, 0, 0, 0)
  const day = today.getTime()
  const month = new Date(today.getFullYear(), today.getMonth(), 1).getTime()
  switch (range) {
    case 'today':
      return { start: day, end: null }
    case '7d':
      return { start: day - 6 * 86400000, end: null }
    case '30d':
      return { start: day - 29 * 86400000, end: null }
    case 'month':
      return { start: month, end: null }
    case 'last_month':
      return { start: new Date(today.getFullYear(), today.getMonth() - 1, 1).getTime(), end: month }
    case 'custom':
      return { start: fromInputDate(customStart), end: fromInputDate(customEnd, true) }
    default:
      return { start: null, end: null }
  }
}

// Chart label for a yyyy-mm-dd day: m/d on the axis, the full date when `full` (tooltips).
export function dayLabel(d, full) {
  if (!d) return ''
  const [, m, day] = d.split('-')
  return full ? d : `${Number(m)}/${Number(day)}`
}
