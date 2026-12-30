> Historical deployment guide: use [v0.9.3 deployment](DEPLOYMENT_V093.md) for current build and runtime settings.

# Capsule Hub v0.9.2 — Neon Auth deployment and recovery

## What changed

Clerk has been replaced by Neon's managed Better Auth. FastAPI remains the only application API. The React frontend uses the standalone `@neon/auth` SDK (0.9.0, pinned), not the Neon Data API, to manage sessions and Google OAuth. FastAPI validates the session JWT on protected requests. Neon manages its own auth schema; Capsule never creates or modifies `neon_auth` tables.

```mermaid
flowchart TD
    A[React Vite on Vercel] -->|Google OAuth and session| B[Neon managed Better Auth]
    A -->|Bearer session JWT| C[FastAPI on Vercel]
    C -->|Public signing keys| B
    C -->|Restricted pooled SQL connection| D[Neon Postgres app schema]
    B --> E[Neon managed auth schema]
```

No new app tables, dependencies on a self-hosted auth server, payments, or feature gating. The existing external identity columns are reused. An identity is keyed by exact branch Auth URL plus signed subject; old Clerk and SQLite users are not matched by email. Existing records are retained and can become inaccessible to the new login until a reviewed ownership mapping is performed.

## Step 1 — Neon console

1. Select the intended database branch (use a development branch first).
2. Enable or confirm managed Better Auth. Copy the branch Auth URL and its JWKS URL from the integration or console. An example Auth URL is `https://ep-example.neonauth.us-east-1.aws.neon.tech/neondb/auth`; the JWKS URL ends in `/.well-known/jwks.json` under that URL.
3. Add `https://cv-creator-frontend.vercel.app` as a trusted origin. Add local origin `http://localhost:3000` if testing locally. Preview deployments need individually approved origins and matching backend CORS; do not enable wildcard domains.
4. Enable Google OAuth in the same branch. For eligible private development testing, use Neon-provided credentials where available; for a public launch configure your own Google OAuth Web application client in Google Cloud, consent screen, and the exact redirect URI displayed by Neon. Enter its client ID and secret in Neon, not in Vite or GitHub. Test sign-in using an authorized account.
5. Keep the Data API disabled if not using it. If already enabled, ensure no application tables are accessible to anonymous or authenticated Data API roles; do not accidentally expose private CV data outside FastAPI. Review role grants and RLS in the Neon console. The backend role should have only the required application DML and sequence permissions, not schema-change permissions.

## Step 2 — Vercel backend

Project root `backend`, FastAPI preset, Python version `.python-version`. `pyproject.toml` identifies `index:app` and executes a config preflight. `vercel.json` sets function duration/exclusions. `index.py` returns a safe 503 if deployment configuration/import fails. These are retained from v0.9.1.

| Variable | Value | Reason |
|---|---|---|
| CAPSULE_ENV | production | Disable local-only behavior |
| CAPSULE_AUTH_MODE | neon | Select managed authentication |
| CAPSULE_LOCAL_INIT | false | Never initialize schema in deployment |
| DATABASE_URL | Existing pooled Neon connection with TLS | Private SQL connection |
| NEON_AUTH_BASE_URL | Exact branch Auth URL | Identity namespace and trusted JWT origin |
| NEON_AUTH_JWKS_URL | Exact branch JWKS URL | Verify Ed25519 signature |
| CORS_ORIGINS | https://cv-creator-frontend.vercel.app | Allow browser calls from actual frontend origin |

Use the actual backend environment variable values already supplied by Neon when available; do not invent new credentials or substitute the unpooled URL. Keep all backend variables in the appropriate Vercel project/environment. Remove old Clerk settings after successful replacement or leave temporarily for rollback to the old code (they are not consumed by v0.9.2). Production and preview must match database/Auth branches. Do not use the production database for automated tests.

## Step 3 — schema readiness

If the existing v0.9/v0.9.1 application schema was correctly initialized, no migration is required. If `/ready` says `schema_pending`, confirm the branch and inspect the actual schema. The unchanged `backend/schema/001_initial_review.sql` is the previously proposed initial schema for an empty app database; it still requires explicit approval before execution. Do not run it against nonempty/incompatible schemas. Never apply changes to the provider-managed schema. Back up existing data and obtain an explicit approved migration for any required change. The API has no automatic PostgreSQL DDL path.

## Step 4 — Vercel frontend

Project root `frontend`, Vite preset, install `npm install` (or `npm ci` after generating and committing a lockfile), build `npm run build`, output `dist`.

```dotenv
VITE_AUTH_MODE=neon
VITE_NEON_AUTH_URL=YOUR_EXACT_NEON_AUTH_BASE_URL
VITE_API_URL=https://cv-creator-eta-puce.vercel.app
VITE_LOCAL_PREVIEW=false
```

Confirm the actual API domain in Vercel. `VITE_NEON_AUTH_URL` must equal the backend's branch Auth URL. It is public, unlike `DATABASE_URL`. Do not add any private credentials to a VITE_ variable. No Clerk publishable key or secret required. Remove unused Clerk variables after validation. No Next.js cookie secret is necessary for this client-only Vite design. Redeploy both projects after setting variables, because Vite embeds public configuration at build time. Use a Vercel plan appropriate for the project's actual commercial/noncommercial usage.

## Step 5 — acceptance checklist

- Backend `/` reports `0.9.2`; `/health` is HTTP 200; `/ready` reports ready, `/auth/me` without credentials is 401, `/api/v1/billing/plans` is public.
- Open the frontend, select Continue with Google, return to workspace, create a record, refresh and verify it persists. Check Free plan endpoint with the same signed-in user.
- Sign out, refresh, and sign in again. Test two separate accounts and verify records are isolated; only the correct account should be able to retrieve or modify its records. Verify old account data was not linked automatically.
- Test Chrome/Edge, plus Safari or browsers with third-party cookies blocked. Neon SDK sends credentials across origins; cross-site cookie restrictions can prevent session recovery. If this occurs, use Neon's documented shared-parent-domain or same-origin proxy approach as a separate reviewed architecture change, rather than disabling browser protections. Real cross-browser behavior is not yet verified.
- Run GitHub Verify Capsule Hub and manual Deployment smoke check. For the smoke job, set repository variables CAPSULE_API_URL and CAPSULE_WEB_URL to the actual public HTTPS origins. CI uses only an isolated SQLite DB and synthetic public config; smoke only reads endpoint status, not authenticated application data.

## Token contract and troubleshooting

Neon's official JWT guide specifies EdDSA/Ed25519, issuer and audience both equal the origin of the Auth URL (not `/neondb/auth`), and 15-minute access tokens. The SDK retrieves a fresh JWT with getSession() when needed; the frontend does not store it in localStorage. FastAPI verifies signature, key ID, issuer, audience, expiry, issued-at, authenticated role and valid subject, rejects banned and anonymous claims and does not accept Clerk tokens. Signed JWTs may remain valid until expiry after logout/revocation; immediate server-side revocation is not implemented. No raw tokens, password values or private CV data should be logged or shared.

| Symptom | Action |
|---|---|
| Build preflight fails | Check named variables, correct environment and redeploy |
| Backend 503 CONFIGURATION_INVALID | Check Vercel backend logs for missing variable names |
| Health OK, readiness 503 | Check DB connectivity or approved schema |
| Google login fails before redirect | Check Neon trusted domains and Google provider |
| Login succeeds but session is unavailable | Verify branch URL match, browser cookies, network requests |
| API 401 after login | Inspect redacted `neon_session_rejected` log; verify issuer/audience/JWKS contract, never send raw JWT |
| API 503 verification unavailable | Check Neon JWKS availability and matching URL |
| API 500 | Match X-Request-ID with backend Vercel runtime logs |

Frontend browser console and GitHub build logs are separate from Vercel runtime logs. Browser errors are not remotely collected. A deployment smoke check only proves public endpoint accessibility, not login. No external monitoring service has been introduced.

## Rollback / remaining scope

Keep v0.9.1 source and settings as a rollback point. Do not delete provider identities or application rows. Reverting code/config to Clerk will not merge Neon-created identities automatically. Google is the initial managed sign-in flow; email/password, account deletion, session revocation beyond JWT expiry, extension OAuth, final 10-table schema consolidation, custom fields and document snapshots are not completed in this release.

Sources: [Neon JWT verification](https://neon.com/docs/auth/guides/plugins/jwt), [Neon auth docs](https://neon.com/docs/auth), [SDK package](https://www.npmjs.com/package/@neon/auth), [Neon Data API access control](https://neon.com/docs/data-api/access-control).
