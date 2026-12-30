import { useEffect, useState } from 'react';
import { createAuthClient } from '@neon/auth';
import { BetterAuthReactAdapter } from '@neon/auth/react/adapters';
import { Button } from '@/components/ui/button';
import { AuthLayout } from '@/layouts/auth-layout';
import { ArrowRight } from 'lucide-react';
import Home from '@/app/page';
import { monitoredFetch, requestReference, report } from '@/lib/diagnostics';

const API = (import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(/\/$/, '');
// Construct lazily: local preview does not need a Neon project.
function makeClient(url: string) {
  return createAuthClient(url, { adapter: BetterAuthReactAdapter({fetchOptions:{credentials:'include'}}), allowAnonymous: false });
}
let client: ReturnType<typeof makeClient> | undefined;
function authClient() {
  return client ??= makeClient(import.meta.env.VITE_NEON_AUTH_URL);
}

function ensureSuccess(result: unknown) {
  if (result && typeof result === 'object' && 'error' in result && result.error) {
    throw new Error('Authentication request failed');
  }
}

export type AccountIntent = 'signin' | 'signup' | 'workspace';

export function NeonConnection({intent}: {intent: AccountIntent}) {
  const auth = authClient();
  const { data, isPending, error, refetch } = auth.useSession();
  const userId = data?.user.id;
  const sessionId = data?.session.id;
  const label = data?.user.email || data?.user.name || 'Account';
  const identity = userId && sessionId ? `${userId}:${sessionId}` : null;
  const [verified, setVerified] = useState<string | null>(null);
  const [status, setStatus] = useState('');
  const [busy, setBusy] = useState(false);
  const [attempt, setAttempt] = useState(0);

  async function getToken(): Promise<string | null> {
    // SDK obtains the signed session JWT, not the opaque session cookie.
    try {
      const result = await auth.getSession();
      ensureSuccess(result);
      const token = result.data?.session.token;
      return typeof token === 'string' && token.split('.').length === 3 ? token : null;
    } catch {
      report('neon_token_unavailable');
      return null;
    }
  }

  useEffect(() => {
    const controller = new AbortController();
    setVerified(null);
    if (isPending || error) { setBusy(false); return; }
    if (!identity) { setBusy(false); if (intent === 'workspace') window.location.replace('/sign-in'); return; }
    if (intent !== 'workspace') { window.location.replace('/app'); return; }
    setBusy(true); setStatus('Connecting to your workspace…');
    async function check() {
      try {
        const token = await getToken();
        if (!token) throw new Error('Session token unavailable. Sign in again.');
        const res = await monitoredFetch(`${API}/auth/me`, {headers:{Authorization:`Bearer ${token}`},signal:controller.signal,cache:'no-store'});
        if (!res.ok) throw new Error((res.status === 503 ? 'Workspace unavailable. Check API readiness and configuration.' : `Session verification failed (${res.status}).`) + (requestReference(res) ? ' Reference: '+requestReference(res) : ''));
        const account = await res.json();
        if (account.auth_mode !== 'neon' || !Number.isInteger(account.id)) throw new Error('Unexpected API response.');
        if (!controller.signal.aborted) setVerified(identity);
      } catch(e) {
        if (!controller.signal.aborted) { report('neon_workspace_connection_failed'); setStatus(e instanceof Error ? e.message : 'Connection failed.'); }
      } finally { if (!controller.signal.aborted) setBusy(false); }
    }
    void check();
    return () => controller.abort();
  }, [identity, isPending, !!error, attempt, intent]);

  async function googleLogin() {
    setBusy(true); setStatus('');
    try {
      ensureSuccess(await auth.signIn.social({provider:'google', callbackURL:window.location.origin + '/app'}));
    } catch {
      report('neon_google_signin_failed');
      setStatus('Google sign-in could not start. Check the trusted origin and Google provider configuration.');
    } finally { setBusy(false); }
  }

  async function signOut() {
    try { ensureSuccess(await auth.signOut()); setVerified(null); setStatus(''); await refetch(); }
    catch { report('neon_signout_failed'); throw new Error('Sign-out failed. Please retry.'); }
  }

  if (intent === 'workspace' && !isPending && !error && identity && verified === identity)
    return <Home key={identity} managed={{getToken, signOut, label}} />;
  const signup = intent === 'signup';
  return <AuthLayout>
    <h1 className="auth-title">{identity || intent === 'workspace' ? 'Your workspace' : signup ? 'Create your workspace.' : 'Welcome back.'}</h1>
    <p className="auth-description">{identity ? 'We are connecting your account to your career data.' : signup ? 'Start with a free account. Keep your experience ready for the next opportunity.' : 'Sign in to continue building your career.'}</p>
    <div className="grid gap-4">
      {isPending ? <p role="status" className="text-sm text-muted-foreground">Loading session…</p> : error ? <>
        <p role="alert" className="text-sm text-muted-foreground">Unable to load your authentication session. Check the connection and try again.</p>
        <Button variant="outline" onClick={()=>void refetch()}>Retry session</Button>
      </> : identity ? <>
        <p role="status" className="text-sm text-muted-foreground">{status || 'Opening your workspace…'}</p>
        {intent==='workspace' && <Button variant="outline" disabled={busy} onClick={()=>setAttempt(x=>x+1)}>Retry connection</Button>}
        <Button variant="ghost" onClick={()=>void signOut().catch(()=>setStatus('Sign-out failed. Please retry.'))}>Sign out</Button>
      </> : intent==='workspace' ? <p role="status" className="text-sm">Opening sign-in…</p> : <>
        <Button className="brand-button h-12 justify-between" disabled={busy} onClick={()=>void googleLogin()}><span className="inline-flex items-center gap-3"><span className="grid size-6 place-items-center rounded-full bg-white font-bold text-[#4285f4]" aria-hidden="true">G</span>{busy ? 'Connecting…' : 'Continue with Google'}</span><ArrowRight/></Button>
        {status && <p role="alert" className="text-sm text-muted-foreground">{status}</p>}
        <p className="text-xs text-muted-foreground">Google is currently the supported sign-in method. Email and password access is planned for a future release.</p>
        <div className="border-t pt-5 text-sm text-muted-foreground">{signup?'Already have an account?':'New to Capsule Hub?'} <a className="brand-ink font-semibold hover:underline" href={signup?'/sign-in':'/sign-up'}>{signup?'Sign in':'Create an account'}</a></div>
      </>}
    </div>
  </AuthLayout>;
}
