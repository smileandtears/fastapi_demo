import { useEffect, useRef, useState } from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import CodeBlock from '../components/CodeBlock'
import { createArticle, deleteArticle, getArticle, importArticle, listArticles } from '../api'

function formatDate(value) {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  const pad = (n) => String(n).padStart(2, '0')
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())} ${pad(date.getHours())}:${pad(date.getMinutes())}`
}

export default function Articles() {
  const [articles, setArticles] = useState([])
  const [title, setTitle] = useState('')
  const [content, setContent] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [file, setFile] = useState(null)
  const [importing, setImporting] = useState(false)
  const [viewing, setViewing] = useState(null)
  const fileInputRef = useRef(null)

  async function load() {
    setLoading(true)
    try {
      const { ok, data } = await listArticles()
      if (ok) setArticles(data)
      else setError(data.detail || '加载失败')
    } catch {
      setError('网络错误，请稍后重试。')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
  }, [])

  async function handleSubmit(event) {
    event.preventDefault()
    setError('')
    setSaving(true)
    try {
      const { ok, data } = await createArticle(title, content)
      if (ok) {
        setArticles([data, ...articles])
        setTitle('')
        setContent('')
      } else {
        setError(data.detail || '发布失败')
      }
    } catch {
      setError('网络错误，请稍后重试。')
    } finally {
      setSaving(false)
    }
  }

  async function handleImport() {
    if (!file) return
    setError('')
    setImporting(true)
    try {
      const { ok, data } = await importArticle(file)
      if (ok) {
        setArticles([data, ...articles])
        setFile(null)
        if (fileInputRef.current) fileInputRef.current.value = ''
      } else {
        setError(data.detail || '导入失败')
      }
    } catch {
      setError('网络错误，请稍后重试。')
    } finally {
      setImporting(false)
    }
  }

  async function handleOpen(id) {
    setError('')
    try {
      const { ok, data } = await getArticle(id)
      if (ok) setViewing(data)
      else setError(data.detail || '加载失败')
    } catch {
      setError('网络错误，请稍后重试。')
    }
  }

  async function handleDelete(id) {
    await deleteArticle(id)
    setArticles((prev) => prev.filter((a) => a.id !== id))
  }

  if (viewing) {
    return (
      <div className="articles">
        <div className="article-detail">
          <button type="button" className="article-back" onClick={() => setViewing(null)}>← 返回列表</button>
          <h2 className="article-detail-title">{viewing.title}</h2>
          <p className="article-date">{formatDate(viewing.created_at)}</p>
          <div className="markdown">
            <ReactMarkdown
              remarkPlugins={[remarkGfm]}
              components={{ pre: CodeBlock }}
            >
              {viewing.content}
            </ReactMarkdown>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="articles">
      {error && <p className="article-error">{error}</p>}

      <div className="article-import">
        <span className="article-import-label">导入文件</span>
        <input
          ref={fileInputRef}
          type="file"
          accept=".md,.txt,.markdown"
          onChange={(e) => setFile(e.target.files?.[0] || null)}
        />
        <button type="button" onClick={handleImport} disabled={!file || importing}>
          {importing ? '导入中…' : '导 入'}
        </button>
      </div>

      <form className="article-form" onSubmit={handleSubmit}>
        <input
          className="article-title-input"
          type="text"
          placeholder="文章标题"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          required
        />
        <textarea
          className="article-content-input"
          placeholder="写点什么…"
          value={content}
          onChange={(e) => setContent(e.target.value)}
          required
        />
        <button type="submit" disabled={saving}>{saving ? '发布中…' : '发 布'}</button>
      </form>

      <div className="article-list">
        {loading ? (
          <p className="article-empty">加载中…</p>
        ) : articles.length === 0 ? (
          <p className="article-empty">还没有文章，写一篇吧。</p>
        ) : (
          articles.map((article) => (
            <article key={article.id} className="article-card">
              <div className="article-card-head">
                <h3 className="article-card-title" onClick={() => handleOpen(article.id)}>{article.title}</h3>
                <button type="button" className="article-delete" onClick={() => handleDelete(article.id)}>删除</button>
              </div>
              <p className="article-date">{formatDate(article.created_at)}</p>
              <p className="article-summary">{article.summary}</p>
              <button type="button" className="article-read" onClick={() => handleOpen(article.id)}>阅读全文</button>
            </article>
          ))
        )}
      </div>
    </div>
  )
}
