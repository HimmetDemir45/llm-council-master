import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    // Geliştirmede /api isteklerini FastAPI backend'ine (8001) yönlendir.
    // Build alınınca frontend zaten backend'den aynı origin'le servis edilir.
    proxy: {
      '/api': 'http://localhost:8001',
    },
  },
})
