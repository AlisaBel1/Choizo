import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
export default defineConfig({
  plugins: [react()],
  server: {
    host: true,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        rewrite: (p) => p.replace(/^\/api/, ''),
        configure: (proxy) => proxy.on('error', (_err, _req, res) => {
          res.writeHead(502, { 'Content-Type': 'application/json' })
          res.end(JSON.stringify({ detail: 'The backend is not running on port 8000.', hint: 'In backend run ./start.sh, then press Try again.' }))
        }),
      },
    },
  },
})
