import { useState, type FormEvent } from 'react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { authError, authErrorCode, ensureSuccess, type NeonClient } from './neon-client';
import { report } from '@/lib/diagnostics';

type Mode = 'signin' | 'signup' | 'verify' | 'forgot' | 'reset';
export function EmailAccess({auth, intent, initialEmail='', onAuthenticated, busy: parentBusy=false,onBusy}: {auth:NeonClient;intent:Mode;initialEmail?:string;onAuthenticated:()=>Promise<void>;busy?:boolean;onBusy?:(value:boolean)=>void}) {
  const [mode,setMode]=useState<Mode>(intent);
  const [email,setEmail]=useState(initialEmail);
  const [name,setName]=useState('');
  const [password,setPassword]=useState('');
  const [otp,setOtp]=useState('');
  const [busy,setBusy]=useState(false);
  const [message,setMessage]=useState('');
  const [error,setError]=useState('');
  function transition(next:Mode) {setMode(next);setPassword('');setOtp('');setError('');setMessage('');}
  async function perform(fn:()=>Promise<void>) {
    if(busy||parentBusy)return;
    setBusy(true);onBusy?.(true);setError('');setMessage('');
    try {await fn();} catch(e) {
      report('neon_email_action_failed');
      if(mode==='signin' && authErrorCode(e)==='EMAIL_NOT_VERIFIED') {transition('verify');setMessage('Enter your verification code, or request a new one.');}
      else setError(authError(e,'Unable to complete this request. Check your connection and try again.'));
    } finally {setBusy(false);onBusy?.(false);}
  }
  function submit(e:FormEvent) {
    e.preventDefault();void perform(async()=>{
      const address=email.trim();
      if(mode==='signup') {
        const result=await auth.signUp.email({email:address,password,name:name.trim()});ensureSuccess(result);
        transition('verify');setMessage('If verification is required, check your inbox for the code. If you already verified your email, sign in.');await onAuthenticated();
      } else if(mode==='signin') {
        ensureSuccess(await auth.signIn.email({email:address,password}));setPassword('');await onAuthenticated();
      } else if(mode==='verify') {
        // Neon Auth 0.9.0 ships the OTP routes without the React client method types.
        ensureSuccess(await auth.$fetch('/email-otp/verify-email',{method:'POST',body:{email:address,otp:otp.trim()}}));transition('signin');setMessage('Email verified. Sign in to continue.');await onAuthenticated();
      } else if(mode==='forgot') {
        // Use the provider's reset-code endpoint; never reveal whether an address exists.
        ensureSuccess(await auth.$fetch('/forget-password/email-otp',{method:'POST',body:{email:address}}));transition('reset');setMessage('If an eligible account exists, a reset code will arrive by email.');
      } else {
        ensureSuccess(await auth.$fetch('/email-otp/reset-password',{method:'POST',body:{email:address,otp:otp.trim(),password}}));transition('signin');setMessage('Password reset. Sign in with your new password.');await onAuthenticated();
      }
    });
  }
  function resend(){void perform(async()=>{ensureSuccess(await auth.$fetch('/email-otp/send-verification-otp',{method:'POST',body:{email:email.trim(),type:'email-verification'}}));setMessage('If verification is pending, a new code will arrive by email.');});}
  const disabled=busy||parentBusy;
  const titles={signin:'Sign in with email',signup:'Create an account with email',verify:'Verify your email',forgot:'Request a password reset',reset:'Set a new password'};
  return <div className="grid gap-4"><h2 className="text-sm font-semibold">{titles[mode]}</h2>
    <form className="grid gap-3" onSubmit={submit}>
      {mode==='signup'&&<div className="grid gap-1.5"><Label htmlFor="auth-name">Name</Label><Input id="auth-name" autoComplete="name" required maxLength={200} value={name} onChange={e=>setName(e.target.value)} disabled={disabled}/></div>}
      <div className="grid gap-1.5"><Label htmlFor="auth-email">Email</Label><Input id="auth-email" type="email" autoComplete="email" required value={email} onChange={e=>setEmail(e.target.value)} disabled={disabled}/></div>
      {(mode==='verify'||mode==='reset')&&<div className="grid gap-1.5"><Label htmlFor="auth-otp">Email verification code</Label><Input id="auth-otp" inputMode="numeric" autoComplete="one-time-code" required pattern="[0-9]+" maxLength={12} value={otp} onChange={e=>setOtp(e.target.value)} disabled={disabled}/></div>}
      {(mode==='signup'||mode==='signin'||mode==='reset')&&<div className="grid gap-1.5"><div className="flex justify-between gap-2"><Label htmlFor="auth-password">{mode==='reset'?'New password':'Password'}</Label>{mode==='signin'&&<a className="brand-ink text-xs hover:underline" href="/forgot-password">Forgot password?</a>}</div><Input id="auth-password" type="password" autoComplete={mode==='signin'?'current-password':'new-password'} required minLength={mode==='signin'?1:8} maxLength={128} value={password} onChange={e=>setPassword(e.target.value)} disabled={disabled}/></div>}
      {error&&<p role="alert" className="text-sm text-destructive">{error}</p>}{message&&<p role="status" className="text-sm text-muted-foreground">{message}</p>}
      <Button className="brand-button" disabled={disabled}>{busy?'Please wait…':{signin:'Sign in',signup:'Create account',verify:'Verify email',forgot:'Send reset code',reset:'Reset password'}[mode]}</Button>
    </form>
    {mode==='verify'&&<Button variant="outline" disabled={disabled||!email.trim()} onClick={resend}>Request another code</Button>}
    {mode==='reset'&&<Button variant="outline" disabled={disabled} onClick={()=>transition('forgot')}>Request another reset code</Button>}
    {mode==='signin'&&<a href="/verify-email" className="brand-ink text-sm hover:underline">Need to verify your email?</a>}
    {mode!=='signin'&&mode!=='signup'&&<a href="/sign-in" className="brand-ink text-sm hover:underline">Back to sign in</a>}
  </div>;
}
