import { useRef, useState } from 'react'

function copyText(text) {
  if (navigator.clipboard && window.isSecureContext) {
    return navigator.clipboard.writeText(text)
  }
  // 非安全上下文（如局域网 http 访问）下的回退方案
  const textarea = document.createElement('textarea')
  textarea.value = text
  textarea.style.position = 'fixed'
  textarea.style.opacity = '0'
  document.body.appendChild(textarea)
  textarea.focus()
  textarea.select()
  try {
    document.execCommand('copy')
  } catch {
    /* 忽略回退失败 */
  }
  document.body.removeChild(textarea)
  return Promise.resolve()
}

export default function CodeBlock({ children, node, ...rest }) {
  const preRef = useRef(null)
  const [copied, setCopied] = useState(false)

  function handleCopy() {
    const text = (preRef.current?.textContent || '').replace(/\n$/, '')
    copyText(text).then(() => {
      setCopied(true)
      setTimeout(() => setCopied(false), 1500)
    })
  }

  return (
    <div className="code-block">
      <button type="button" className="code-copy" onClick={handleCopy}>
        {copied ? '已复制' : '复制'}
      </button>
      <pre ref={preRef} {...rest}>{children}</pre>
    </div>
  )
}
