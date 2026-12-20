import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig(() => {
  // Vercel has no local Vite proxy; its browser bundle must point to Render.
  // Checks `if (process.env.BGV_VERCEL === '1' || process.env.VERCEL === '1') {` and runs the matching branch only.
  if (process.env.BGV_VERCEL === '1' || process.env.VERCEL === '1') {
    // Creates or updates the value declared in `let apiOrigin;`.
    let apiOrigin;
    try {
      apiOrigin = new URL(process.env.VITE_API_BASE);
    } catch {
      // Stops execution and throws `throw new Error('Set VITE_API_BASE to the HTTPS origin of the Render API.');`.
      throw new Error('Set VITE_API_BASE to the HTTPS origin of the Render API.');
    }
    // Checks `if (` and runs the matching branch only.
    if (
      apiOrigin.protocol !== 'https:' ||
      apiOrigin.username || apiOrigin.password ||
      apiOrigin.pathname !== '/' || apiOrigin.search || apiOrigin.hash
    ) {
      // Stops execution and throws `throw new Error('VITE_API_BASE must be an HTTPS origin without a path, credentials, query, or fragment.');`.
      throw new Error('VITE_API_BASE must be an HTTPS origin without a path, credentials, query, or fragment.');
    }
  }

  return {
    plugins: [react()],
    server: {
      port: 5173,
      host: 'localhost',
      proxy: {
        '/api': 'http://localhost:8080'
      }
    }
  };
});