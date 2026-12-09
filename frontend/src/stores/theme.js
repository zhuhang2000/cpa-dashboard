import { reactive } from 'vue'

const VALID_THEMES = ['christmas', 'light', 'dark']

function readBaseTheme() {
  try {
    return localStorage.getItem('portal-base-theme') === 'dark' ? 'dark' : 'light'
  } catch {
    return 'light'
  }
}

let baseTheme = readBaseTheme()
const initial = document.documentElement.dataset.theme
if (initial === 'light' || initial === 'dark') baseTheme = initial

// theme-init.js has already restored the preference before first paint.
export const themeStore = reactive({
  theme: VALID_THEMES.includes(initial) ? initial : 'christmas',
})

export function setTheme(next) {
  if (!VALID_THEMES.includes(next)) return
  themeStore.theme = next
  document.documentElement.setAttribute('data-theme', next)
  if (next === 'light' || next === 'dark') {
    baseTheme = next
    try {
      localStorage.setItem('portal-base-theme', next)
    } catch {
      /* ignore */
    }
  }
  try {
    localStorage.setItem('portal-theme', next)
  } catch {
    /* ignore */
  }
}

export function toggleTheme() {
  setTheme(themeStore.theme === 'dark' ? 'light' : 'dark')
}

export function toggleChristmas() {
  setTheme(themeStore.theme === 'christmas' ? baseTheme : 'christmas')
}
