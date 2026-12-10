import './home.css'

function formatDate(value) {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  const pad = (n) => String(n).padStart(2, '0')
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())} ${pad(date.getHours())}:${pad(date.getMinutes())}`
}

async function init() {
  try {
    const resp = await fetch('/api/me')
    if (resp.status === 401 || !resp.ok) {
      window.location.href = '/'
      return
    }

    const user = await resp.json()
    document.title = `${user.username} 的个人主页`
    document.getElementById('username').textContent = user.username
    document.getElementById('seal').textContent = (user.username[0] || '?').toUpperCase()
    document.getElementById('user-id').textContent = user.id
    document.getElementById('user-username').textContent = user.username
    document.getElementById('user-created').textContent = formatDate(user.created_at)
  } catch (err) {
    window.location.href = '/'
  }
}

document.getElementById('logout-form').addEventListener('submit', async (event) => {
  event.preventDefault()
  await fetch('/api/auth/logout', { method: 'POST' })
  window.location.href = '/'
})

init()
