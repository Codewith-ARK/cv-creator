import { useEffect, useState } from 'react';
import { createAuthClient } from '@neon/auth';
import { BetterAuthReactAdapter } from '@neon/auth/react/adapters';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { ThemeToggle } from '@/components/theme-toggle';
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

export function NeonConnection() {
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
    if (!identity || isPending || error) { setBusy(false); return; }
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
  }, [identity, isPending, !!error, attempt]);

  async function googleLogin() {
    setBusy(true); setStatus('');
    try {
      ensureSuccess(await auth.signIn.social({provider:'google', callbackURL:window.location.origin + '/'}));
    } catch {
      report('neon_google_signin_failed');
      setStatus('Google sign-in could not start. Check the trusted origin and Google provider configuration.');
    } finally { setBusy(false); }
  }

  async function signOut() {
    try { ensureSuccess(await auth.signOut()); setVerified(null); setStatus(''); await refetch(); }
    catch { report('neon_signout_failed'); throw new Error('Sign-out failed. Please retry.'); }
  }

  if (!isPending && !error && identity && verified === identity)
    return <Home key={identity} managed={{getToken, signOut, label}} />;
  return <main className="grid min-h-svh place-items-center p-6">
    <div className="absolute right-6 top-6"><ThemeToggle /></div>
    <Card className="w-full max-w-md">
      <CardHeader><CardTitle>Capsule Hub</CardTitle><CardDescription>Your personal career workspace.</CardDescription></CardHeader>
      <CardContent className="grid gap-4">
        {isPending ? <p role="status">Loading session…</p> : error ? <>
          <p role="alert" className="text-sm text-muted-foreground">Unable to load your authentication session. Check the connection and try again.</p>
          <Button variant="outline" onClick={()=>void refetch()}>Retry session</Button>
        </> : !identity ? <>
          <Button disabled={busy} onClick={()=>void googleLogin()}>{busy ? 'Connecting…' : 'Continue with Google'}</Button>
          {status && <p role="alert" className="text-sm text-muted-foreground">{status}</p>}
        </> : <>
          <p role="status" className="text-sm text-muted-foreground">{status}</p>
          <Button variant="outline" disabled={busy} onClick={()=>setAttempt(x=>x+1)}>Retry connection</Button>
          <Button variant="ghost" onClick={()=>void signOut().catch(()=>setStatus('Sign-out failed. Please retry.'))}>Sign out</Button>
        </>}
      </CardContent>
    </Card>
  </main>;
}
