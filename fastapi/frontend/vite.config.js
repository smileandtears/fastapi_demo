import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      // 开发模式下把 /api 和 /page 请求代理到 FastAPI 后端
      '/api': 'http://127.0.0.1:8000',
      '/page': 'http://127.0.0.1:8000',
    },
  },
})
