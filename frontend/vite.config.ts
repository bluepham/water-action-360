import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  resolve: {
    preserveSymlinks: true,
  },
  server: {
    host: '0.0.0.0',
    port: 5186,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8036',
        changeOrigin: true,
      },
      '/uploads': {
        target: 'http://127.0.0.1:8036',
        changeOrigin: true,
      },
      '/v1': {
        target: 'http://127.0.0.1:8036',
        changeOrigin: true,
      },
    },
  },
  test: {
    environment: 'jsdom',
    globals: true,
  },
});
