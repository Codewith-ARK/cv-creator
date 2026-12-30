import { useEffect, useState } from 'react';
import { authClient, ensureSuccess } from './neon-client';
import { EmailAccess } from './email-access';
import { AccountSettings } from './account-settings';
import { Button } from '@/components/ui/button';
import { AuthLayout } from '@/layouts/auth-layout';
import { ArrowRight } from 'lucide-react';
import Home from '@/app/page';
import { monitoredFetch, requestReference, report } from '@/lib/diagnostics';

function accountReturn(consume=true){try{const value=sessionStorage.getItem('capsule:account-return');if(consume)sessionStorage.removeItem('capsule:account-return');return value==='/account'||value==='/account#feedback'?value:'/app'}catch{return '/app'}}
const API = (import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(/\/$/, '');
export type AccountIntent = 'signin' | 'signup' | 'workspace' | 'account' | 'verify' | 'forgot' | 'reset';

export function NeonConnection({intent}: {intent: AccountIntent}) {
  const auth = authClient();
  const { data, isPending, error, refetch } = auth.useSession();
  const userId = data?.user.id;
  const sessionId = data?.session.id;
  const label = data?.user.email || data?.user.name || 'Account';
  const protectedRoute = intent === 'workspace' || intent === 'account';
  const recoveryRoute = intent === 'verify' || intent === 'forgot' || intent === 'reset';
  const identity = userId && sessionId ? `${userId}:${sessionId}` : null;
  const [sessionResolved, setSessionResolved] = useState(false);
  useEffect(()=>{if(!isPending)setSessionResolved(true)},[isPending]);
  const [verified, setVerified] = useState<string | null>(null);
  const [status, setStatus] = useState('');
  const [busy, setBusy] = useState(false);
  const [emailBusy,setEmailBusy] = useState(false);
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
    if (!identity) { setBusy(false); if (protectedRoute) {if(intent==='account')try{sessionStorage.setItem('capsule:account-return',location.hash==='#feedback' ? '/account#feedback':'/account')}catch{} window.location.replace('/sign-in');} return; }
    if (recoveryRoute) { setBusy(false); return; }
    if (!protectedRoute) { window.location.replace(data?.user.emailVerified === false ? '/verify-email' : accountReturn()); return; }
    if (data?.user.emailVerified === false) { window.location.replace('/verify-email'); return; }
    setBusy(true); setStatus('Connecting to your workspace…');
    async function check() {
      try {
        const token = await getToken();
        if (!token) throw new Error('Session token unavailable. Sign in again.');
        const res = await monitoredFetch(`${API}/auth/me`, {headers:{Authorization:`Bearer ${token}`},signal:controller.signal,cache:'no-store'});
        if (!res.ok) throw new Error((res.status === 503 ? 'Workspace unavailable. Check API readiness and configuration.' : `Session verification failed (${res.status}).`) + (requestReference(res) ? ' Reference: '+requestReference(res) : ''));
        const account = await res.json();
        if (account.auth_mode !== 'neon' || !Number.isInteger(account.id)) throw new Error('Unexpected API response.');
        if (!controller.signal.aborted) {setVerified(identity);if(intent==='account')accountReturn();}
      } catch(e) {
        if (!controller.signal.aborted) { report('neon_workspace_connection_failed'); setStatus(e instanceof Error ? e.message : 'Connection failed.'); }
      } finally { if (!controller.signal.aborted) setBusy(false); }
    }
    void check();
    return () => controller.abort();
  }, [identity, isPending, !!error, attempt, intent, data?.user.emailVerified]);

  async function googleLogin() {
    setBusy(true); setStatus('');
    try {
      ensureSuccess(await auth.signIn.social({provider:'google', callbackURL:window.location.origin + accountReturn(false)}));
    } catch {
      report('neon_google_signin_failed');
      setStatus('Google sign-in could not start. Check the trusted origin and Google provider configuration.');
    } finally { setBusy(false); }
  }

  async function signOut() {
    try { ensureSuccess(await auth.signOut()); setVerified(null); setStatus(''); await refetch(); window.location.replace('/sign-in'); }
    catch { report('neon_signout_failed'); throw new Error('Sign-out failed. Please retry.'); }
  }

  if (intent === 'workspace' && !isPending && !error && identity && data?.user.emailVerified !== false && verified === identity)
    return <Home key={identity} managed={{getToken, signOut, label}} />;
  if (intent === 'account' && !isPending && !error && data?.user && identity && data?.user.emailVerified !== false && verified === identity) return <AccountSettings auth={auth} user={data.user} getToken={getToken} onRefresh={async()=>{await refetch()}} onSignOut={signOut}/>;
  const signup = intent === 'signup';
  if (recoveryRoute && (sessionResolved || !isPending) && !error) return <AuthLayout><h1 className="auth-title">{intent==='verify'?'Verify your email.':'Recover your account.'}</h1><p className="auth-description">Your email codes are issued and verified by Neon Auth.</p><EmailAccess auth={auth} intent={intent} initialEmail={data?.user.email||''} onAuthenticated={async()=>{await refetch()}}/>{identity&&<Button className="mt-4" variant="ghost" asChild><a href="/app">Return to workspace</a></Button>}</AuthLayout>;
  return <AuthLayout>
    <h1 className="auth-title">{identity || protectedRoute ? 'Your workspace' : signup ? 'Create your workspace.' : 'Welcome back.'}</h1>
    <p className="auth-description">{identity ? 'We are connecting your account to your career data.' : signup ? 'Start with a free account. Keep your experience ready for the next opportunity.' : 'Sign in to continue building your career.'}</p>
    <div className="grid gap-4">
      {isPending && (protectedRoute || !sessionResolved) ? <p role="status" className="text-sm text-muted-foreground">Loading session…</p> : error ? <>
        <p role="alert" className="text-sm text-muted-foreground">Unable to load your authentication session. Check the connection and try again.</p>
        <Button variant="outline" onClick={()=>void refetch()}>Retry session</Button>
      </> : identity && !recoveryRoute ? <>
        <p role="status" className="text-sm text-muted-foreground">{status || 'Opening your workspace…'}</p>
        {protectedRoute && <Button variant="outline" disabled={busy} onClick={()=>setAttempt(x=>x+1)}>Retry connection</Button>}
        <Button variant="ghost" onClick={()=>void signOut().catch(()=>setStatus('Sign-out failed. Please retry.'))}>Sign out</Button>
      </> : protectedRoute ? <p role="status" className="text-sm">Opening sign-in…</p> : <>
        <Button className="brand-button h-12 justify-between" disabled={busy||emailBusy} onClick={()=>void googleLogin()}><span className="inline-flex items-center gap-3"><span className="grid size-6 place-items-center rounded-full bg-white font-bold text-[#4285f4]" aria-hidden="true">G</span>{busy ? 'Connecting…' : 'Continue with Google'}</span><ArrowRight/></Button>
        {status && <p role="alert" className="text-sm text-muted-foreground">{status}</p>}
        <div className="flex items-center gap-3 text-xs text-muted-foreground"><div className="h-px flex-1 bg-border"/>or use email<div className="h-px flex-1 bg-border"/></div><EmailAccess auth={auth} intent={signup?'signup':'signin'} busy={busy} onBusy={setEmailBusy} onAuthenticated={async()=>{await refetch()}}/>
        <div className="border-t pt-5 text-sm text-muted-foreground">{signup?'Already have an account?':'New to Capsule Hub?'} <a className="brand-ink font-semibold hover:underline" href={signup?'/sign-in':'/sign-up'}>{signup?'Sign in':'Create an account'}</a></div>
      </>}
    </div>
  </AuthLayout>;
}
