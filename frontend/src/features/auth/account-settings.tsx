import {useState,type FormEvent} from 'react';
import {Button} from '@/components/ui/button';
import {Input} from '@/components/ui/input';
import {Label} from '@/components/ui/label';
import {AuthLayout} from '@/layouts/auth-layout';
import {ensureSuccess, type NeonClient} from './neon-client';
import {report} from '@/lib/diagnostics';
export function AccountSettings({auth,user,onRefresh,onSignOut}:{auth:NeonClient;user:{name:string;email:string;emailVerified:boolean};onRefresh:()=>Promise<void>;onSignOut:()=>Promise<void>}) {
  const [name,setName]=useState(user.name);const [busy,setBusy]=useState(false);const [status,setStatus]=useState('');const [error,setError]=useState('');
  async function action(fn:()=>Promise<void>){setBusy(true);setError('');setStatus('');try{await fn();}catch{report('neon_account_action_failed');setError('Unable to update your account. Please try again.');}finally{setBusy(false)}}
  function save(e:FormEvent){e.preventDefault();void action(async()=>{ensureSuccess(await auth.updateUser({name:name.trim()}));await onRefresh();setStatus('Account name updated.');})}
  return <AuthLayout><h1 className="auth-title">Account settings</h1><p className="auth-description">Manage your sign-in identity. Career profile details are edited separately in Career Vault.</p><form onSubmit={save} className="grid gap-3"><Label htmlFor="account-name">Account name</Label><Input id="account-name" required maxLength={200} value={name} onChange={e=>setName(e.target.value)} disabled={busy}/><Label htmlFor="account-email">Email</Label><Input id="account-email" value={user.email} readOnly/><p className="text-sm text-muted-foreground">{user.emailVerified?'Email verified':'Email verification pending'}</p><Button disabled={busy||!name.trim()}>Save name</Button></form><div className="mt-5 grid gap-3 border-t pt-5"><Button asChild variant="outline"><a href="/forgot-password">Reset password by email</a></Button>{!user.emailVerified&&<Button asChild variant="outline"><a href="/verify-email">Verify email</a></Button>}<Button variant="outline" disabled={busy} onClick={()=>void action(onSignOut)}>Sign out</Button><Button asChild variant="ghost"><a href="/app">Return to workspace</a></Button></div>{error&&<p role="alert" className="mt-3 text-sm text-destructive">{error}</p>}{status&&<p role="status" className="mt-3 text-sm">{status}</p>}</AuthLayout>;
}
