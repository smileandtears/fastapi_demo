async function request(url, options = {}) {
  const resp = await fetch(url, options)
  const data = await resp.json().catch(() => ({}))
  return { ok: resp.ok, status: resp.status, data }
}

export const login = (username, password) =>
  request('/api/auth/login', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username, password }),
  })

export const register = (username, password) =>
  request('/api/auth/register', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username, password }),
  })

export const logout = () => request('/api/auth/logout', { method: 'POST' })

export const me = () => request('/api/me')

export const listArticles = () => request('/api/articles')

export const getArticle = (id) => request(`/api/articles/${id}`)

export const createArticle = (title, content) =>
  request('/api/articles', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ title, content }),
  })

export const deleteArticle = (id) => request(`/api/articles/${id}`, { method: 'DELETE' })

export const importArticle = (file) => {
  const formData = new FormData()
  formData.append('file', file)
  return request('/api/articles/import', { method: 'POST', body: formData })
}
