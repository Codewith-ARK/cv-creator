import React from 'react';
import { createRoot } from 'react-dom/client';
import { ThemeProvider } from '@/components/theme-provider';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import Home from '@/app/page';
import { NeonConnection } from '@/features/auth/neon-connection';
import { WorkspaceErrorBoundary } from '@/features/auth/error-boundary';
import { report } from '@/lib/diagnostics';
import './app/globals.css';

const mode = import.meta.env.VITE_AUTH_MODE || (import.meta.env.DEV ? 'legacy' : '');
const authUrl = import.meta.env.VITE_NEON_AUTH_URL;
const local = ['localhost','127.0.0.1'].includes(window.location.hostname);
function App() {
  if (mode === 'legacy' && local) return <Home />;
  const issues = [];
  if (mode !== 'neon') issues.push('VITE_AUTH_MODE');
  try { const u = new URL(authUrl || ''); if (u.protocol !== 'https:' || u.username || u.password || u.search || u.hash || !u.pathname.replace(/\/$/, '').endsWith('/auth')) throw new Error(); } catch { issues.push('VITE_NEON_AUTH_URL'); }
  try {
    const api = new URL(import.meta.env.VITE_API_URL || (local ? 'http://localhost:8000' : ''));
    const localApi = local && api.protocol === 'http:' && ['localhost', '127.0.0.1'].includes(api.hostname);
    if ((!localApi && api.protocol !== 'https:') || api.username || api.password || api.search || api.hash || api.pathname !== '/') throw new Error();
  } catch { issues.push('VITE_API_URL'); }
  if (issues.length) {
    report('frontend_configuration_invalid', {code: issues.join(',')});
    return <main className="grid min-h-svh place-items-center p-6"><Card className="w-full max-w-md"><CardHeader><CardTitle>Configuration incomplete</CardTitle><CardDescription>Authentication is unavailable. The deployment owner needs to check the following settings and rebuild.</CardDescription></CardHeader><CardContent className="grid gap-2"><ul className="list-disc pl-5 text-sm" role="alert">{issues.map(issue=><li key={issue}>{issue}</li>)}</ul><p className="text-xs text-muted-foreground">Reference: FRONTEND_CONFIG_INVALID</p></CardContent></Card></main>;
  }
  return <NeonConnection />;
}
window.addEventListener('error', ()=>report('browser_error', {code:'BROWSER_ERROR'}));
window.addEventListener('unhandledrejection', ()=>report('unhandled_rejection', {code:'PROMISE_REJECTED'}));
createRoot(document.getElementById('root')!).render(<React.StrictMode><ThemeProvider><WorkspaceErrorBoundary><App /></WorkspaceErrorBoundary></ThemeProvider></React.StrictMode>);
