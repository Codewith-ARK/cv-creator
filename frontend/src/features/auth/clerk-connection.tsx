import { useEffect, useState } from 'react';
import { SignInButton, useAuth, useClerk } from '@clerk/react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { ThemeToggle } from '@/components/theme-toggle';

const API = (import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(/\/$/, '');

export function ClerkConnection() {
  const { isLoaded, isSignedIn, getToken } = useAuth();
  const { signOut } = useClerk();
  const [status, setStatus] = useState('');
  const [busy, setBusy] = useState(false);
  async function check(signal?: AbortSignal) {
    setBusy(true); setStatus('Checking API session…');
    try {
      const token = await getToken();
      if (!token) throw new Error('Session unavailable. Sign in again.');
      const res = await fetch(`${API}/auth/clerk/session`, { headers: { Authorization: `Bearer ${token}` }, signal, cache: 'no-store' });
      if (!res.ok) throw new Error(`Session verification failed (${res.status}).`);
      const result = await res.json();
      if (result.authenticated !== true) throw new Error('Unexpected API response.');
      if (!signal?.aborted) setStatus('Session verified. Workspace access awaits the approved account schema.');
    } catch (e) {
      if (!signal?.aborted) setStatus(e instanceof Error ? e.message : 'Connection failed.');
    } finally { if (!signal?.aborted) setBusy(false); }
  }
  useEffect(() => {
    const controller = new AbortController();
    if (isLoaded && isSignedIn) void check(controller.signal);
    return () => controller.abort();
    // Clerk session changes trigger a fresh verification; explicit retry below.
  }, [isLoaded, isSignedIn, getToken]);
  return <main className="grid min-h-svh place-items-center p-6">
    <div className="absolute right-6 top-6"><ThemeToggle /></div>
    <Card className="w-full max-w-md">
      <CardHeader><CardTitle>Capsule Hub</CardTitle><CardDescription>Development authentication check</CardDescription></CardHeader>
      <CardContent className="grid gap-4">
        {!isLoaded ? <p>Loading session…</p> : !isSignedIn ? <SignInButton mode="modal"><Button>Sign in</Button></SignInButton> : <>
          <p role="status" className="text-sm text-muted-foreground">{status}</p>
          <Button variant="outline" disabled={busy} onClick={() => void check()}>Retry connection</Button>
          <Button variant="ghost" onClick={() => void signOut()}>Sign out</Button>
        </>}
      </CardContent>
    </Card>
  </main>;
}
