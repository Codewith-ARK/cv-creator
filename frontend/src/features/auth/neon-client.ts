import { createAuthClient } from '@neon/auth';
import { BetterAuthReactAdapter } from '@neon/auth/react/adapters';

function makeClient(url: string) {
  return createAuthClient(url, { adapter: BetterAuthReactAdapter({fetchOptions:{credentials:'include'}}), allowAnonymous: false });
}
export type NeonClient = ReturnType<typeof makeClient>;

// @neon/auth 0.9.0 installs these methods at runtime, but its React client
// declaration widens the plugin list and omits them. Check before using them.
type EmailOtpClient = NeonClient & {
  emailOtp: {
    verifyEmail: (input: {email:string;otp:string}) => Promise<unknown>;
    resetPassword: (input: {email:string;otp:string;password:string}) => Promise<unknown>;
    sendVerificationOtp: (input: {email:string;type:'email-verification'}) => Promise<unknown>;
  };
  forgetPassword: {emailOtp: (input: {email:string}) => Promise<unknown>};
};

function hasEmailOtpMethods(auth: NeonClient): auth is EmailOtpClient {
  return ('emailOtp' in auth && auth.emailOtp && typeof auth.emailOtp === 'object' &&
      'verifyEmail' in auth.emailOtp && typeof auth.emailOtp.verifyEmail === 'function' &&
      'resetPassword' in auth.emailOtp && typeof auth.emailOtp.resetPassword === 'function' &&
      'sendVerificationOtp' in auth.emailOtp && typeof auth.emailOtp.sendVerificationOtp === 'function' &&
      'forgetPassword' in auth && auth.forgetPassword && typeof auth.forgetPassword === 'object' &&
      'emailOtp' in auth.forgetPassword && typeof auth.forgetPassword.emailOtp === 'function') === true;
}

export function emailOtpClient(auth: NeonClient): EmailOtpClient {
  if (hasEmailOtpMethods(auth)) return auth;
  throw new Error('Email code authentication is unavailable.');
}
let client: NeonClient | undefined;
export function authClient() { return client ??= makeClient(import.meta.env.VITE_NEON_AUTH_URL); }

// Only expose allowlisted error codes, never provider messages or credentials.
export class AuthFailure extends Error {
  constructor(public readonly code: string) { super('Authentication request failed'); }
}
export function ensureSuccess(result: unknown) {
  if (result && typeof result === 'object' && 'error' in result && result.error) {
    const error = result.error;
    const code = typeof error === 'object' && 'code' in error && typeof error.code === 'string' ? error.code : '';
    throw new AuthFailure(code);
  }
}
export function authError(error: unknown, fallback: string) {
  const code = error instanceof AuthFailure ? error.code : '';
  switch(code) {
    case 'EMAIL_NOT_VERIFIED': return 'Verify your email before signing in.';
    case 'INVALID_EMAIL_OR_PASSWORD': return 'Email or password is incorrect.';
    case 'INVALID_OTP': case 'OTP_EXPIRED': case 'TOO_MANY_ATTEMPTS': return 'The code is invalid or expired. Request a new code and try again.';
    case 'PASSWORD_TOO_SHORT': return 'Choose a password of at least 8 characters.';
    case 'PASSWORD_TOO_LONG': return 'Choose a shorter password.';
    case 'TOO_MANY_REQUESTS': return 'Too many attempts. Try again later.';
    default: return fallback;
  }
}
