import { createAuthClient } from '@neon/auth';
import { BetterAuthReactAdapter } from '@neon/auth/react/adapters';

function makeClient(url: string) {
  return createAuthClient(url, { adapter: BetterAuthReactAdapter({fetchOptions:{credentials:'include'}}), allowAnonymous: false });
}
export type NeonClient = ReturnType<typeof makeClient>;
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
