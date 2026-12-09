// Applies the saved theme before first paint (kept external to satisfy the CSP).
var theme = 'christmas'
try {
  var saved = localStorage.getItem('portal-theme')
  if (saved === 'light' || saved === 'dark' || saved === 'christmas') theme = saved
} catch (e) {}
document.documentElement.setAttribute('data-theme', theme)
