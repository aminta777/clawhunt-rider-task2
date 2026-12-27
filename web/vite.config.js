import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// API base from VITE_API_BASE_URL (default http://localhost:8000).
// No dev proxy: the H5 talks to the backend via the absolute base URL,
// so the same build works in `vite preview` and in the Docker image.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    strictPort: true,
  },
  preview: {
    port: 4173,
    strictPort: true,
  },
})
