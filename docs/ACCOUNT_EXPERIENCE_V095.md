# Capsule Hub v0.9.5 — Account experience and onboarding

## Baseline and scope
Derived from the delivered v0.9.4 ZIP, not a later locally corrected checkout. No newer local validation report was provided. The approved violet accent, split-screen layout, public pages, action-oriented overview and existing career/document behavior remain. No production writes, schema migration, Git push, paid service or new dependencies. The runtime backend, migrations, schema SQL, Vercel configuration and pnpm lockfile are unchanged. A backend contract test is added.

## Routes and account lifecycle
- `/sign-in`: Google plus managed email/password sign-in.
- `/sign-up`: Google or name/email/password registration. Email signup proceeds to the code form; verified auto-sign-in (when provider enabled) goes to `/app`.
- `/verify-email`: enter email and verification code; request another code. This is also accessible directly if sign-in reports EMAIL_NOT_VERIFIED.
- `/forgot-password`: request a reset code, then set a new password. `/reset-password` is a direct entry to the code and new-password form. No code/password persisted in storage or URL. Provider handles expiry, throttling, and reset tokens.
- `/account`: authenticated account name update, read-only sign-in email, verification status, password recovery and logout. Career profile remains separate. Email change, linked-provider management, account deletion and session list are deferred.
- `/app`: verified session and backend account check before workspace; onboarding for empty workspaces. Public marketing remains independent of auth.

### Provider contract and operator setup
Neon branch Settings > Better Auth: enable email signup and sign-in, require email verification before sign-in, send verification on signup, choose **Verification code (OTP)**, configure password reset via code and revoke sessions on password reset. Verify Google and trusted origins remain correct. Optional auto-sign-in after verification is supported; without it the user signs in normally. Use dedicated email delivery for public production (shared SMTP is for development). Check sender, actual code arrival, provider settings and limits on the development branch; do not add SMTP keys to Vite or FastAPI. No new environment variables. Provider verification must be enforced server-side in Neon; client checks are UX only. Do not test on production accounts or turn off verification to bypass an error.

The current official SDK documentation shows `signUp.email`, `signIn.email`, `emailOtp.verifyEmail`, `emailOtp.sendVerificationOtp`, `forgetPassword.emailOtp`, `emailOtp.resetPassword` and `updateUser`. Code uses those documented methods with the existing BetterAuthReactAdapter and pinned @neon/auth 0.9.0. The installed SDK registers the Email OTP plugin and exposes these methods at runtime, but its React client declaration widens the plugin list and omits the OTP methods. `emailOtpClient` checks that all four methods exist before use, without an unchecked type assertion or custom HTTP endpoint. The SDK remains lazy-initialized. Live provider behavior still needs verification on a development branch. Sources: https://neon.com/docs/auth/guides/plugins/email-otp and https://neon.com/docs/reference/javascript-sdk. No custom password hashing in hosted mode, email dispatch, or bearer-token persistence is added. Existing legacy local login remains only for loopback development. Account settings and recovery are not available in legacy mode.

## Onboarding
1. Profile: first/last name, headline, city/country, optional career contact email/phone. Load existing profile before editing, send only these fields through PATCH `/api/v1/profile`; other existing fields are preserved by API. No fabricated profile information.
2. Career foundation: choose one education, experience, project or skills group; send to the existing typed API. Experience requires dates or a current role; education/project do not invent dates. Skills use a real named group. Skip without creating records.
3. First document: fetch current `/blocks`, explicitly select existing blocks and a title, POST `/resumes`. No empty document created by wizard. Existing live-linked résumé semantics remain (snapshots deferred).

All steps skippable. Setup opens automatically only after successful workspace load when blocks, capsules and résumés are empty. Existing users are not forced through it. Completion/skip is saved only as a browser-local boolean scoped to API, auth namespace and internal account ID; no new database column. Saved career data is persisted by existing APIs, not local storage. A user without documents can reopen guided setup from overview. Reloading during partial setup can return to overview if data exists; manual reopen starts from profile, not a cross-device step checkpoint. No automatic POST retries; if a response is lost, inspect the Vault before repeating creation. Completion is not cross-device. This is a deliberate no-schema decision. No change to document snapshots, live references, custom fields or workspace navigation in this release.

## Implementation decisions
- Retain native document navigation from v0.9.4 and SPA fallback. New account routes are noindex. No router package or new UI library.
- Keep forms native with existing shadcn inputs/buttons and HTML validation; managed auth validates credentials and codes. Safe fixed error messages; no provider raw errors, codes, passwords or token values logged.
- Separate `neon-client.ts`, `email-access.tsx`, `account-settings.tsx` and `onboarding.tsx`; avoid rewriting the large workspace component. Account settings is a protected separate page, linked from sidebar.
- Preserve `/auth/me` verification and backend ownership rules. Onboarding contract uses same endpoints as Career Vault. No auth identity linking by email.

## Local agent checklist (required before deploy)
1. Preserve .git, private env files, data, lockfile. Apply this archive. If there are later local v0.9.4 fixes, reconcile them before replacing files.
2. `corepack pnpm@10.26.0 install --frozen-lockfile`, `corepack pnpm@10.26.0 run typecheck`, `corepack pnpm@10.26.0 run build` in frontend. Verify pinned SDK methods and types, no type bypass. Run backend isolated unittest suite and compilation.
3. On development Neon branch with email verification required: email signup, code resend, invalid/expired code, successful verification, email login, wrong credentials, Google login, refresh, logout, recovery (including non-existing address), new password and old-password rejection. Check session revocation and provider rate limits. Confirm signed-in recovery and direct route navigation. Verify browser console contains no secrets.
4. In two separate development accounts: skip all steps; profile only; education/experience/project/skills; create a résumé from saved blocks; refresh; existing users unaffected; verify private data isolation, failed API handling and keyboard/mobile/dark-mode layout. Test Safari/strict cookie settings. Verify account name update and return to app.
5. Update docs/VALIDATION.md with actual output and any SDK compatibility changes. Deploy only after these pass; no production migrations or schema changes.
