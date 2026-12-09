import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig(({ mode }) => {
  const { VITE_API_URL = 'http://127.0.0.1:8000' } = loadEnv(mode, process.cwd(), '')
  const proxy = { target: VITE_API_URL, changeOrigin: true }

  return {
    plugins: [react()],
    server: {
      port: 5173,
      proxy: {
        '/health': proxy,
        '/predict': proxy,
      },
    },
  }
})
