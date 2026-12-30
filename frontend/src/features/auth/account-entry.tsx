import { useEffect } from 'react';
import Home from '@/app/page';
import { AuthLayout } from '@/layouts/auth-layout';
import { Button } from '@/components/ui/button';
import { NeonConnection, type AccountIntent } from './neon-connection';
import { report } from '@/lib/diagnostics';

const mode = import.meta.env.VITE_AUTH_MODE || (import.meta.env.DEV ? 'legacy' : '');
const authUrl = import.meta.env.VITE_NEON_AUTH_URL;
const local = ['localhost','127.0.0.1'].includes(window.location.hostname);

function LocalEntry({intent}: {intent: AccountIntent}) {
  const signedIn = !!sessionStorage.getItem('capsule-token');
  const redirect = signedIn && intent !== 'workspace' ? '/app' : !signedIn && intent === 'workspace' ? '/sign-in' : null;
  useEffect(()=>{if(redirect)window.location.replace(redirect)},[redirect]);
  return redirect ? <AuthLayout><p role="status">Opening your workspace…</p></AuthLayout> : <Home initialRegister={intent==='signup'}/>;
}

export default function AccountEntry({intent}: {intent: AccountIntent}) {
  if (mode === 'legacy' && local) return ['signin','signup','workspace'].includes(intent) ? <LocalEntry intent={intent}/> : <AuthLayout><h1 className="auth-title">Managed account feature</h1><p className="auth-description">Email verification, recovery and account settings require Neon Auth. Local SQLite accounts are for development only.</p><Button asChild><a href="/app">Return to workspace</a></Button></AuthLayout>;
  const issues: string[] = [];
  if (mode !== 'neon') issues.push('VITE_AUTH_MODE');
  try { const u = new URL(authUrl || ''); if (u.protocol !== 'https:' || u.username || u.password || u.search || u.hash || !u.pathname.replace(/\/$/, '').endsWith('/auth')) throw new Error(); } catch { issues.push('VITE_NEON_AUTH_URL'); }
  try {
    const api = new URL(import.meta.env.VITE_API_URL || (local ? 'http://localhost:8000' : ''));
    const localApi = local && api.protocol === 'http:' && ['localhost','127.0.0.1'].includes(api.hostname);
    if ((!localApi && api.protocol !== 'https:') || api.username || api.password || api.search || api.hash || api.pathname !== '/') throw new Error();
  } catch { issues.push('VITE_API_URL'); }
  if (issues.length) {
    report('frontend_configuration_invalid', {code: issues.join(',')});
    return <AuthLayout><h1 className="auth-title">Configuration incomplete</h1><p className="auth-description">Authentication is unavailable. The deployment owner needs to check the following settings and rebuild.</p><ul className="list-disc pl-5 text-sm mb-4" role="alert">{issues.map(issue=><li key={issue}>{issue}</li>)}</ul><p className="text-xs text-muted-foreground mb-5">Reference: FRONTEND_CONFIG_INVALID</p><Button variant="outline" asChild><a href="/">Return home</a></Button></AuthLayout>;
  }
  return <NeonConnection intent={intent}/>;
}
