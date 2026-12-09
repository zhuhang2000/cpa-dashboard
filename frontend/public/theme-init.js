// Applies the saved theme before first paint (kept external to satisfy the CSP).
var ROLLOUT = 'christmas-2026'
var theme = 'christmas'
try {
  var saved = localStorage.getItem('portal-theme')
  if (localStorage.getItem('portal-theme-rollout') !== ROLLOUT) {
    if (saved === 'light' || saved === 'dark') {
      localStorage.setItem('portal-base-theme', saved)
    }
    localStorage.setItem('portal-theme', 'christmas')
    localStorage.setItem('portal-theme-rollout', ROLLOUT)
  } else if (saved === 'light' || saved === 'dark' || saved === 'christmas') {
    theme = saved
  }
} catch (e) {}
document.documentElement.setAttribute('data-theme', theme)
