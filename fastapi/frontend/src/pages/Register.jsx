import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { register } from '../api'
import MapleLeaves from '../components/MapleLeaves'
import '../styles/login.css'

export default function Register() {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [confirm, setConfirm] = useState('')
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const [loading, setLoading] = useState(false)
  const navigate = useNavigate()

  async function handleSubmit(event) {
    event.preventDefault()
    setError('')
    setSuccess('')

    if (password !== confirm) {
      setError('两次输入的密码不一致。')
      return
    }

    setLoading(true)
    try {
      const { ok, data } = await register(username, password)
      if (ok && data.success) {
        setSuccess('注册成功，正在跳转登录页…')
        setTimeout(() => navigate('/'), 1200)
      } else {
        setError(data.message || '注册失败，请重试。')
      }
    } catch {
      setError('网络错误，请稍后重试。')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="auth-page">
      <MapleLeaves />
      <div className="scroll">
        <div className="seal">注</div>

        <div className="leaf-icon">
          <svg viewBox="0 0 100 100"><use href="#maple" /></svg>
        </div>

        <h1>注册账号</h1>
        <p className="subtitle">创建你的账号</p>

        {error && <p className="error">{error}</p>}
        {success && <p className="success">{success}</p>}
        <form onSubmit={handleSubmit}>
          <input type="text" name="username" placeholder="用户名" value={username} onChange={(e) => setUsername(e.target.value)} required />
          <input type="password" name="password" placeholder="密码" value={password} onChange={(e) => setPassword(e.target.value)} required />
          <input type="password" name="confirm" placeholder="确认密码" value={confirm} onChange={(e) => setConfirm(e.target.value)} required />
          <button type="submit" disabled={loading}>{loading ? '注册中…' : '注 册'}</button>
        </form>

        <p className="switch">已有账号？<Link to="/">去登录</Link></p>
      </div>
    </div>
  )
}
