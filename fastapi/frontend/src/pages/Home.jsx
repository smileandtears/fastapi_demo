import { useEffect, useState } from 'react'
import { Navigate, useNavigate } from 'react-router-dom'
import { logout, me } from '../api'
import MapleLeaves from '../components/MapleLeaves'
import Articles from './Articles'
import '../styles/home.css'

const NAV_ITEMS = [
  { key: 'home', label: '个人主页' },
  { key: 'blog', label: '文章' },
  { key: 'album', label: '相册' },
  { key: 'guestbook', label: '留言板' },
  { key: 'links', label: '友情链接' },
  { key: 'about', label: '关于我' },
  { key: 'settings', label: '设置' },
]

function formatDate(value) {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  const pad = (n) => String(n).padStart(2, '0')
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())} ${pad(date.getHours())}:${pad(date.getMinutes())}`
}

export default function Home() {
  const [user, setUser] = useState(null)
  const [unauthorized, setUnauthorized] = useState(false)
  const [active, setActive] = useState('home')
  const navigate = useNavigate()

  useEffect(() => {
    me()
      .then(({ ok, data }) => {
        if (!ok) {
          setUnauthorized(true)
          return
        }
        setUser(data)
        document.title = `${data.username} 的个人主页`
      })
      .catch(() => setUnauthorized(true))
  }, [])

  async function handleLogout(event) {
    event.preventDefault()
    await logout()
    navigate('/')
  }

  if (unauthorized) return <Navigate to="/" replace />
  if (!user) return null

  const activeItem = NAV_ITEMS.find((item) => item.key === active) || NAV_ITEMS[0]

  return (
    <div className="home-page">
      <MapleLeaves />

      <aside className="sidebar">
        <div className="sidebar-brand">
          <span className="sidebar-seal">{(user.username[0] || '?').toUpperCase()}</span>
          <span className="sidebar-name">{user.username}</span>
        </div>

        <nav className="sidebar-nav">
          {NAV_ITEMS.map((item) => (
            <button
              key={item.key}
              type="button"
              className={active === item.key ? 'nav-item active' : 'nav-item'}
              onClick={() => setActive(item.key)}
            >
              {item.label}
            </button>
          ))}
        </nav>

        <div className="sidebar-footer">
          <form onSubmit={handleLogout}>
            <button type="submit" className="logout-btn">退出登录</button>
          </form>
        </div>
      </aside>

      <main className={active === 'about' ? 'main main-about' : active === 'blog' ? 'main main-feed' : 'main'}>
        {active === 'home' ? (
          <div className="scroll">
            <div className="seal">{(user.username[0] || '?').toUpperCase()}</div>

            <div className="leaf-icon">
              <svg viewBox="0 0 100 100"><use href="#maple" /></svg>
            </div>

            <h1>{user.username}</h1>
            <p className="greeting">欢 迎 回 来</p>

            <div className="poem">
              停车坐爱枫林晚，霜叶红于二月花
              <span className="from">—— 唐 · 杜牧《山行》</span>
            </div>

            <div className="divider" />

            <div className="info">
              <div className="row"><span className="label">用户 ID</span><span className="value">{user.id}</span></div>
              <div className="row"><span className="label">用户名</span><span className="value">{user.username}</span></div>
              <div className="row"><span className="label">注册时间</span><span className="value">{formatDate(user.created_at)}</span></div>
            </div>

            <div className="actions">
              <a href="/page/" onClick={(event) => { event.preventDefault(); setActive('about') }}>我的主页</a>
            </div>
          </div>
        ) : active === 'about' ? (
          <iframe className="page-frame" src="/page/" title="关于我" />
        ) : active === 'blog' ? (
          <Articles />
        ) : (
          <div className="placeholder">
            <p className="placeholder-title">「{activeItem.label}」</p>
            <p className="placeholder-sub">功能开发中，敬请期待</p>
          </div>
        )}
      </main>
    </div>
  )
}
