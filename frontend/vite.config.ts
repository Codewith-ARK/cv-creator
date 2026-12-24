import { defineConfig, loadEnv } from 'vite';
import react from '@vitejs/plugin-react';
import { fileURLToPath } from 'node:url';
export default defineConfig(({command, mode}) => {
  if (command === 'build' && (process.env.VERCEL === '1' || process.env.CAPSULE_CHECK_DEPLOY_ENV === '1')) {
    const env = {...loadEnv(mode, process.cwd(), 'VITE_'), ...process.env};
    const issues: string[] = [];
    if (env.VITE_AUTH_MODE !== 'neon') issues.push('VITE_AUTH_MODE');
    try { const u = new URL(env.VITE_NEON_AUTH_URL || ''); if (u.protocol !== 'https:' || u.username || u.password || u.search || u.hash || !u.pathname.replace(/\/$/, '').endsWith('/auth')) throw new Error(); } catch { issues.push('VITE_NEON_AUTH_URL'); }
    try {
      const u = new URL(env.VITE_API_URL || '');
      if (u.protocol !== 'https:' || u.username || u.password || u.search || u.hash || (u.pathname !== '/' && u.pathname !== '')) throw new Error();
    } catch { issues.push('VITE_API_URL'); }
    if (env.VITE_LOCAL_PREVIEW === 'true') issues.push('VITE_LOCAL_PREVIEW');
    if (issues.length) throw new Error('[capsule] Deployment configuration invalid: '+issues.join(', '));
    console.info('[capsule] Deployment environment preflight passed (values redacted).');
  }
  return {plugins: [react()], resolve: { alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) } }, server: {port:3000, strictPort:true}, preview:{port:3000, strictPort:true}};
});
