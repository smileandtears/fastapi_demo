import './login.css'

const form = document.getElementById('login-form')
const errorEl = document.getElementById('error')

form.addEventListener('submit', async (event) => {
  event.preventDefault()

  const data = new FormData(form)
  errorEl.hidden = true

  try {
    const resp = await fetch('/api/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        username: data.get('username'),
        password: data.get('password'),
      }),
    })

    const result = await resp.json()
    if (resp.ok && result.success) {
      window.location.href = '/home'
      return
    }

    errorEl.textContent = result.message || '登录失败，请重试。'
    errorEl.hidden = false
  } catch (err) {
    errorEl.textContent = '网络错误，请稍后重试。'
    errorEl.hidden = false
  }
})
