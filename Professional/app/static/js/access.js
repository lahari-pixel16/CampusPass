(() => {
  const form = document.querySelector('.access form')
  const field = form.elements.namedItem('password')
  const toggle = form.querySelector('.reveal')
  if (field.autocomplete === 'new-password') field.placeholder = 'At least 8 characters'
  function reveal(show) {
    field.type = show ? 'text' : 'password'
    toggle.textContent = show ? 'Hide password' : 'Show password'
  }
  toggle.hidden = false
  toggle.addEventListener('click', () => reveal(field.type === 'password'))
  form.addEventListener('submit', () => reveal(false))
  window.addEventListener('pagehide', () => reveal(false))
})()
