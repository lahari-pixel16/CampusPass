(() => {
  const html = document.documentElement
  const system = matchMedia('(prefers-color-scheme: dark)')
  let chosen
  try { chosen = localStorage.getItem('theme') } catch {}
  function render() {
    const dark = chosen === 'dark' || (chosen !== 'light' && system.matches)
    html.classList.toggle('dark', dark)
    html.dataset.bsTheme = dark ? 'dark' : 'light'
    html.style.colorScheme = html.dataset.bsTheme
    const button = document.getElementById('theme')
    if (!button) return
    button.title = dark ? 'Switch to light theme' : 'Switch to dark theme'
    button.setAttribute('aria-pressed', String(dark))
    button.querySelector('span').textContent = dark ? 'Light' : 'Dark'
    window.dispatchEvent(new Event('campus-theme'))
  }
  render()
  document.addEventListener('DOMContentLoaded', () => {
    document.getElementById('theme').addEventListener('click', () => {
      chosen = html.classList.contains('dark') ? 'light' : 'dark'
      try { localStorage.setItem('theme', chosen) } catch {}
      render()
    })
    render()
  })
  system.addEventListener('change', render)
  window.addEventListener('storage', event => {
    if (event.key === 'theme' || event.key === null) {
      chosen = event.newValue
      render()
    }
  })
})()
