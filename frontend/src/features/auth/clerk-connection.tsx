import { useEffect, useRef, useState } from 'react';
import { SignInButton, useAuth, useClerk, useUser } from '@clerk/react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { ThemeToggle } from '@/components/theme-toggle';
import Home from '@/app/page';

const API = (import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(/\/$/, '');

export function ClerkConnection() {
  const { isLoaded, isSignedIn, getToken, userId, sessionId } = useAuth();
  const { user } = useUser();
  const { signOut } = useClerk();
  const tokenGetter = useRef(getToken);
  tokenGetter.current = getToken;
  const [verifiedSession, setVerifiedSession] = useState<string | null>(null);
  const [status, setStatus] = useState('');
  const [attempt, setAttempt] = useState(0);
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    const controller = new AbortController();
    if (!isLoaded || !isSignedIn || !sessionId) { setVerifiedSession(null); return; }
    setVerifiedSession(null); setBusy(true); setStatus('Connecting to your workspace…');
    async function check() {
      try {
        const token = await tokenGetter.current();
        if (!token) throw new Error('Session unavailable. Sign in again.');
        const res = await fetch(`${API}/auth/me`, {headers:{Authorization:`Bearer ${token}`},signal:controller.signal,cache:'no-store'});
        if (!res.ok) throw new Error(res.status===503?'Workspace database is not ready. Check the API configuration.':`Session verification failed (${res.status}).`);
        const account = await res.json();
        if (account.auth_mode !== 'clerk' || !Number.isInteger(account.id)) throw new Error('Unexpected API response.');
        if (!controller.signal.aborted) setVerifiedSession(sessionId ?? null);
      } catch(e) { if (!controller.signal.aborted) setStatus(e instanceof Error?e.message:'Connection failed.'); }
      finally { if(!controller.signal.aborted) setBusy(false); }
    }
    void check();
    return () => controller.abort();
  }, [isLoaded, isSignedIn, sessionId, attempt]);
  if (isLoaded && isSignedIn && sessionId && verifiedSession === sessionId)
    return <Home key={`${userId}:${sessionId}`} managed={{getToken, signOut:()=>signOut(), label:user?.primaryEmailAddress?.emailAddress || user?.fullName || 'Account'}} />;
  return <main className="grid min-h-svh place-items-center p-6">
    <div className="absolute right-6 top-6"><ThemeToggle /></div>
    <Card className="w-full max-w-md">
      <CardHeader><CardTitle>Capsule Hub</CardTitle><CardDescription>Your personal career workspace.</CardDescription></CardHeader>
      <CardContent className="grid gap-4">
        {!isLoaded ? <p>Loading session…</p> : !isSignedIn ? <SignInButton mode="modal"><Button>Sign in or create an account</Button></SignInButton> : <>
          <p role="status" className="text-sm text-muted-foreground">{status}</p>
          <Button variant="outline" disabled={busy} onClick={()=>setAttempt(x=>x+1)}>Retry connection</Button>
          <Button variant="ghost" onClick={()=>void signOut().catch(()=>setStatus('Sign-out failed. Please retry.'))}>Sign out</Button>
        </>}
      </CardContent>
    </Card>
  </main>;
}
