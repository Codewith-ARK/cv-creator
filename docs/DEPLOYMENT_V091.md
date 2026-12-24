> Historical document: any Clerk setup or earlier deployment instructions are superseded by [v0.9.2 Neon Auth deployment](DEPLOYMENT_V092.md). Database approval requirements still apply.

# Capsule Hub v0.9.1 — deployment diagnosis and recovery

## Evidence and limitations

GitHub main inspected at `9ef696191a92cae9e5de7491e92c529b016ea04a`. No workflow runs were returned and no `.github/workflows` appeared in its tree. The screenshots show a Vercel 500 FUNCTION_INVOCATION_FAILED and the frontend's config guard. Actual Vercel logs and hidden env values were not accessible. The backend imports raise on missing/invalid CORS_ORIGINS, CLERK_AUTHORIZED_PARTIES, CLERK_ISSUER, DATABASE_URL, or authentication mode. The frontend guard triggers on incorrect VITE_AUTH_MODE, absent VITE_CLERK_PUBLISHABLE_KEY, or missing/non-HTTPS VITE_API_URL. These are candidate causes, not verified runtime exceptions. The screenshots show the frontend key is Production-only. No provider credentials were accessed; no deployment or database change was executed.

## Backend Vercel project

Root directory `backend`, framework FastAPI, Python 3.12, no custom output directory. Let the repository's `pyproject.toml` build script run; clear any project dashboard Build Command override that skips it. `index.py` is the explicit entrypoint; it returns a safe 503 if configuration is invalid or the application fails to import. `vercel.json` configures this entrypoint and its duration. Existing FastAPI code and Docker path remain intact.

Set these variables in Vercel project Settings > Environment Variables:

| Variable | Value | Why |
|---|---|---|
| CAPSULE_ENV | production | Fail-closed deployment mode |
| CAPSULE_AUTH_MODE | clerk | Managed identity; no local JWT login |
| CAPSULE_LOCAL_INIT | false | Explicitly disable local initialization |
| DATABASE_URL | Neon pooled PostgreSQL URL with sslmode=require | Private runtime connection only; copy from Neon if missing |
| CORS_ORIGINS | https://cv-creator-frontend.vercel.app | Exact frontend origin, no slash or path |
| CLERK_AUTHORIZED_PARTIES | https://cv-creator-frontend.vercel.app | Validates Clerk token azp; must include CORS origins |
| CLERK_ISSUER | Exact HTTPS Clerk Frontend API origin from the same instance as frontend publishable key | JWT issuer and JWKS source; no /v1, JWKS path or trailing slash |
| CLERK_AUDIENCE | Leave unset unless the session token actually uses an audience | Optional audience validation |

The frontend URL above is taken from your screenshot. Change both origin settings when moving to a custom domain. Verify the backend URL in Vercel Domains; the screenshot shows `https://cv-creator-eta-puce.vercel.app`. Check DATABASE_URL above the visible scroll area; DATABASE_URL_UNPOOLED and POSTGRES_URL are not accepted substitutes in this version. Don't duplicate connection strings unnecessarily. Neon Auth/AI variables provisioned by the marketplace are not consumed by Capsule. Clerk secret key is not used by this backend; no need to store it in the frontend project. Delete it there if no other code needs it. Do not share or log it. A non-VITE secret is not automatically exposed by Vite, but is unnecessary here.

Use distinct Preview variables: separate Neon development branch, matching Clerk development instance, exact allowed preview origin. Do not connect arbitrary previews to production data. Keep the preview host stable for allowlists; do not use wildcards. Redeploy backend after changing values.

## Frontend Vercel project

Root directory `frontend`, Vite, install `npm install` (or `npm ci` once a lockfile is generated and committed), build `npm run build`, output `dist`.

| Variable | Value |
|---|---|
| VITE_AUTH_MODE | clerk |
| VITE_API_URL | https://cv-creator-eta-puce.vercel.app (confirm actual backend domain) |
| VITE_CLERK_PUBLISHABLE_KEY | pk_test_... for private dev testing; pk_live_... for production from matching Clerk instance |
| VITE_LOCAL_PREVIEW | false |

All must be set for the actual Vercel environment being built. Set preview separately with its matching backend and Clerk test key. Vite variables are compiled at build time: redeploy after changes. Never use VITE_ for passwords or secrets. The build preflight now fails with variable names only rather than producing an unusable website.

## Clerk and Google administrator checklist

For zero-cost private testing, use a Clerk development instance with Google enabled (shared OAuth credentials where provided by Clerk); use a Neon development branch. A Vercel deployment labeled Production can be used for private technical testing, but this is not the same as a public production Clerk launch. Production Clerk requires an owned domain and DNS setup. For actual launch:

1. Create the Clerk production instance and configure the custom domain/DNS records shown in Clerk. Link the custom frontend domain in Vercel, then update backend origins.
2. In Clerk SSO connections, enable Google for all users, sign-up/sign-in, and custom credentials. Copy the exact authorized redirect URI from Clerk, not a guessed callback path.
3. Google Cloud Console / Google Auth Platform: configure branding, support contact, audience (External for public users), scopes, and OAuth client type Web application. Set authorized JS origins as required for the app and paste the exact Clerk redirect URI into authorized redirect URIs. Complete test-user, publishing and verification steps as applicable. If organization policies block OAuth, Google admin must approve the app/scopes.
4. Put Google Client ID/Secret directly in Clerk, never Vite or GitHub. Test Google login via Clerk Account Portal first; check Clerk application logs for oauth_callback.failed if it fails.
5. Set matching Clerk pk_live_ key in frontend, issuer in backend; redeploy both. No Google secret is needed by Capsule FastAPI for JWT validation.

## Database gate

No migrations are run by Vercel builds, runtime initialization, or GitHub workflows. Test reviewed SQL `backend/schema/001_initial_review.sql` once in an isolated Neon branch before approving any production schema. Do not blindly rerun it on an existing schema. Use a direct admin connection for reviewed schema setup and a restricted pooled runtime user afterward. `/ready` checks required tables/columns without writing; 503 schema_pending means connect to the correct initialized database. No changes to the v0.9 schema in this release.

## Verification order

1. Redeploy backend and open `/`, `/health` (expect `{"status":"ok"}`), then `/ready` (expect `{"status":"ready"}`). Configuration fallback 503 has `CONFIGURATION_INVALID` or `STARTUP_FAILED`; Vercel logs include variable names or redacted traceback frames. No schema should be created as part of troubleshooting.
2. Open `/docs`, then `/auth/me` without a token (expect 401). This verifies the API route exists and authentication is enforced. A DB schema still needs explicit review/initialization.
3. Redeploy frontend, open browser console and network tabs, sign in with Google. Expect `/auth/me` 200 and workspace render. First verified login creates only the user's normal application record; no DDL. Copy a request reference for failures.
4. Confirm reload/session recovery, sign out, sign in again; check another account cannot see the first account's data. Use test data only.
5. In GitHub Actions, run Verify Capsule Hub. To manually check live public endpoints, create repository variables CAPSULE_API_URL and CAPSULE_WEB_URL (HTTPS origins only) and run Deployment smoke check. It checks HTTP and API status shape; frontend check is HTML availability only, not browser or OAuth verification. No secrets or production DB access needed. Do not schedule repeated readiness checks that keep Neon awake.

## Where logs appear

- GitHub Actions: dependency installation, backend tests (temporary SQLite), frontend typecheck/build, and optional manual HTTP smoke check with response status/request ID. No provider deployment triggered by these workflows. GitHub Actions can't collect unrelated Vercel runtime logs automatically.
- Vercel backend Logs: structured request events (route template, method, status, duration, reference); config failures, database/schema failures, Clerk rejection/JWKS errors, safe exception frame locations. Logs exclude raw exception text, request bodies, headers, SQL parameters, user data, and secrets from our diagnostic code. Vercel/platform logs remain subject to platform behavior.
- Vercel build logs: backend and frontend configuration preflight; names only, no values. Backend preflight requires a deployed environment indicator (VERCEL=1 or CAPSULE_ENV=production). Runtime fallback remains fail-closed.
- Browser DevTools Console: fixed diagnostic categories, failed API status/request ID, configuration names, React render errors. UI shows errors and request references. Browser-only errors aren't automatically sent to GitHub or Vercel; no public telemetry collector or paid service added. Some SDK/browser/platform errors may occur before our code runs.
- Clerk Dashboard Application Logs: OAuth failures such as oauth_callback.failed.

Hobby runtime logs have limited retention; reproduce the issue, open Logs immediately and filter by 500/503. Search the Capsule request ID in the message field (distinct from Vercel's own request ID). Do not share raw credentials, JWTs, OAuth codes, or CV data when reporting issues.

## Changes and tests

New: `backend/index.py`, `backend/pyproject.toml`, `backend/app/deployment_config.py`, `backend/app/check_deployment.py`, `backend/app/diagnostics.py`, `backend/tests/test_diagnostics.py`; `frontend/src/lib/diagnostics.ts`, `frontend/src/features/auth/error-boundary.tsx`; `.github/workflows/verify.yml`, `.github/workflows/deployment-smoke.yml`. Updated backend main, readiness, Clerk verification, Vercel config; frontend entrypoint, Vite config, Clerk connection and API wrapper. Existing feature logic, schema, and visual design are preserved.

Validation: local backend unittest suite, synthetic missing-config startup, redacted exception handling, config validator, request references; TypeScript syntax/transpilation and YAML parsing. Full dependency-backed frontend build, live Neon/Clerk, actual Vercel deployment and GitHub workflow execution not verified in this environment (npm packages absent). This is a candidate release, not a production verification. No GitHub commits or pushes performed. Complete ZIP is based on the supplied v0.9 archive; preserve local changes and credentials when replacing files. Old overlay `payload/` is not included.

## Official references

- https://vercel.com/docs/frameworks/backend/fastapi
- https://vercel.com/docs/logs/runtime
- https://vercel.com/docs/errors/function_invocation_failed
- https://clerk.com/docs/guides/development/deployment/production
- https://clerk.com/docs/guides/configure/auth-strategies/social-connections/google
