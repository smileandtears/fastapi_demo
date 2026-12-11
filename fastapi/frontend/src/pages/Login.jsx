import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { login } from '../api'
import MapleLeaves from '../components/MapleLeaves'
import '../styles/login.css'

export default function Login() {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const navigate = useNavigate()

  async function handleSubmit(event) {
    event.preventDefault()
    setError('')
    setLoading(true)
    try {
      const { ok, data } = await login(username, password)
      if (ok && data.success) {
        navigate('/home')
      } else {
        setError(data.message || '登录失败，请重试。')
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
        <div className="seal">登</div>

        <div className="leaf-icon">
          <svg viewBox="0 0 100 100"><use href="#maple" /></svg>
        </div>

        <h1>欢迎登录</h1>
        <p className="subtitle">请输入用户名和密码</p>

        {error && <p className="error">{error}</p>}
        <form onSubmit={handleSubmit}>
          <input type="text" name="username" placeholder="用户名" value={username} onChange={(e) => setUsername(e.target.value)} required />
          <input type="password" name="password" placeholder="密码" value={password} onChange={(e) => setPassword(e.target.value)} required />
          <button type="submit" disabled={loading}>{loading ? '登录中…' : '登 录'}</button>
        </form>

        <p className="switch">还没有账号？<Link to="/register">立即注册</Link></p>
      </div>
    </div>
  )
}
