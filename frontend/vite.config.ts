import { defineConfig } from 'vite';
export default defineConfig({
  base: process.env.VITE_BASE || '/',
  server: { proxy: { '/api': 'http://localhost:8000' } },
});
