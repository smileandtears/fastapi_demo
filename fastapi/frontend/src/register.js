import './login.css'

const form = document.getElementById('register-form')
const errorEl = document.getElementById('error')
const successEl = document.getElementById('success')

form.addEventListener('submit', async (event) => {
  event.preventDefault()

  const data = new FormData(form)
  errorEl.hidden = true
  successEl.hidden = true

  const password = data.get('password')
  const confirm = data.get('confirm')
  if (password !== confirm) {
    errorEl.textContent = '两次输入的密码不一致。'
    errorEl.hidden = false
    return
  }

  try {
    const resp = await fetch('/api/auth/register', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        username: data.get('username'),
        password,
      }),
    })

    const result = await resp.json()
    if (resp.ok && result.success) {
      successEl.textContent = '注册成功，正在跳转登录页…'
      successEl.hidden = false
      setTimeout(() => {
        window.location.href = '/'
      }, 1200)
      return
    }

    errorEl.textContent = result.message || '注册失败，请重试。'
    errorEl.hidden = false
  } catch (err) {
    errorEl.textContent = '网络错误，请稍后重试。'
    errorEl.hidden = false
  }
})
