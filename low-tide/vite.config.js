import { defineConfig } from 'vite';
export default defineConfig({
  base: './',
  build: { target: 'es2022', chunkSizeWarningLimit: 2000, assetsInlineLimit: 0 },
  server: { port: 5173 }, preview: { port: 4173 },
  test: { include: ['tests/**/*.test.js'] },
});
