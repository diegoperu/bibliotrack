import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    // Solo localhost di default: Vite 5 ha CVE sul dev server (fs.deny bypass su Windows).
    // Per provare da un dispositivo in LAN: npm run dev -- --host
    proxy: {
      '/auth':   { target: 'http://localhost:8000', changeOrigin: true },
      '/books':  { target: 'http://localhost:8000', changeOrigin: true },
      '/users':  { target: 'http://localhost:8000', changeOrigin: true },
      '/isbn':   { target: 'http://localhost:8000', changeOrigin: true },
      '/loans':  {
        target: 'http://localhost:8000',
        changeOrigin: true,
        // /loans è anche una pagina React: al reload il browser chiede HTML, non l'API
        bypass: (req) => (req.headers.accept?.includes('text/html') ? '/index.html' : undefined),
      },
      '/static': { target: 'http://localhost:8000', changeOrigin: true },
      '/health': { target: 'http://localhost:8000', changeOrigin: true },
    },
  },
})
