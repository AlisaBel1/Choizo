import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// host: true -> the app is reachable from a phone on the same Wi-Fi (http://<Mac IP>:5173)
// /api is forwarded to the FastAPI backend, so the phone never needs the backend address.
export default defineConfig({
  plugins: [react()],
  server: {
    host: true,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        rewrite: (p) => p.replace(/^\/api/, ''),
        // backend not started -> a clear message instead of a bare 500
        configure: (proxy) => proxy.on('error', (_err, _req, res) => {
          res.writeHead(502, { 'Content-Type': 'application/json' })
          res.end(JSON.stringify({ detail: 'The backend is not running on port 8000.', hint: 'In backend run ./start.sh, then press Try again.' }))
        }),
      },
    },
  },
})
