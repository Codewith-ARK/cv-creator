import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import { fileURLToPath } from 'node:url';
export default defineConfig({
  plugins: [react()], base: './',
  resolve: {alias: {'@':fileURLToPath(new URL('./src',import.meta.url))}},
  publicDir: fileURLToPath(new URL('../extension/static',import.meta.url)),
  build:{outDir:fileURLToPath(new URL('../extension/dist',import.meta.url)),emptyOutDir:true,rollupOptions:{input:fileURLToPath(new URL('./companion.html',import.meta.url))}}
});
