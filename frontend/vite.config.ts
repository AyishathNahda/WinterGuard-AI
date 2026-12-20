import { defineConfig, loadEnv, type UserConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig(({ command, mode }): UserConfig => {
  const api = loadEnv(mode, '.', 'VITE_').VITE_API_BASE_URL
  if (command === 'build' && !/^https:\/\/[a-z0-9-]+\.execute-api\.ap-south-1\.amazonaws\.com\/?$/.test(api ?? '')) {
    throw new Error('Set VITE_API_BASE_URL to the HTTPS Mumbai HTTP API origin before building.')
  }
  return {
    server: { host: '127.0.0.1', port: mode === 'demo' ? 5174 : 5173, strictPort: true,
      proxy: mode === 'demo' ? {
        '/simulation/': { target: 'http://127.0.0.1:3000', rewrite: path => path.slice('/simulation'.length) },
      } : mode === 'live' ? {
        '/live/': { target: 'http://127.0.0.1:3001', rewrite: path => path.slice('/live'.length) },
      } : undefined,
    },
    plugins: [react(), tailwindcss()],
  }
})
