import { useEffect, useState } from 'react'
import { Navigate, useNavigate } from 'react-router-dom'
import { logout, me } from '../api'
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

const LEAVES = [
  { left: '6%', width: '30px', height: '30px', color: '#b8442f', dx: '70px', rot: '400deg', o: '.5', duration: '16s', delay: '-3s' },
  { left: '16%', width: '22px', height: '22px', color: '#a63c2f', dx: '40px', rot: '320deg', o: '.45', duration: '13s', delay: '-8s' },
  { left: '30%', width: '36px', height: '36px', color: '#c0563a', dx: '-30px', rot: '520deg', o: '.4', duration: '19s', delay: '-6s' },
  { left: '48%', width: '20px', height: '20px', color: '#8f2f1f', dx: '25px', rot: '280deg', o: '.5', duration: '12s', delay: '-1s' },
  { left: '62%', width: '28px', height: '28px', color: '#b8442f', dx: '60px', rot: '460deg', o: '.42', duration: '15s', delay: '-10s' },
  { left: '76%', width: '34px', height: '34px', color: '#a63c2f', dx: '-45px', rot: '380deg', o: '.48', duration: '18s', delay: '-4s' },
  { left: '88%', width: '24px', height: '24px', color: '#c0563a', dx: '-20px', rot: '340deg', o: '.44', duration: '14s', delay: '-7s' },
  { left: '94%', width: '26px', height: '26px', color: '#8f2f1f', dx: '-55px', rot: '440deg', o: '.4', duration: '17s', delay: '-12s' },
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
      <svg xmlns="http://www.w3.org/2000/svg" style={{ display: 'none' }}>
        <symbol id="maple" viewBox="0 0 100 100">
          <path fill="currentColor" d="M50 2 L62 18 L88 16 L78 36 L96 56 L70 58 L78 84 L58 72 L50 70 L42 72 L22 84 L30 58 L4 56 L22 36 L12 16 L38 18 Z" />
          <path fill="none" stroke="currentColor" strokeWidth="4" strokeLinecap="round" d="M50 70 L50 96" />
        </symbol>
      </svg>

      {LEAVES.map((leaf) => (
        <span
          key={leaf.left}
          className="leaf"
          style={{
            left: leaf.left,
            width: leaf.width,
            height: leaf.height,
            color: leaf.color,
            '--dx': leaf.dx,
            '--rot': leaf.rot,
            '--o': leaf.o,
            animationDuration: leaf.duration,
            animationDelay: leaf.delay,
          }}
        />
      ))}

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

      <main className="main">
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
              <a href="/page/">我的主页</a>
            </div>
          </div>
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
