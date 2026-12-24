> Historical document: any Clerk setup or earlier deployment instructions are superseded by [v0.9.2 Neon Auth deployment](DEPLOYMENT_V092.md). Database approval requirements still apply.

# Capsule Hub v0.9 - Deployment and authentication

Release candidate. Baseline: the delivered v0.6.1 archive. This release preserves the existing Career Vault, capsule and resume UI and API; it is NOT the full redesigned document studio. No production database or Vercel/Clerk project was accessed. Free/Pro catalog remains code-defined, with no payments or feature locks.

## 1. Architecture

```mermaid
flowchart TD
  Browser[React/Vite on Vercel] -->|Sign in, session| Clerk[Clerk]
  Browser -->|Authorization: Bearer short-lived JWT| API[FastAPI on Vercel]
  API -->|Verify signature with cached public JWKS| Clerk
  API -->|Pooled TLS connection| Neon[(Neon PostgreSQL)]
  Dev[Local Docker or Uvicorn] -->|Local development only| SQLite[(SQLite)]
  Review[Reviewed SQL, manual one-time execution] -.-> Neon
```

Keep FastAPI; Vercel natively detects `app/main.py` and its `app` variable. Django would require a rewrite with no current benefit. Two Vercel projects use the same GitHub repository with different Root Directories. No Docker deployment is needed on Vercel; Docker remains for local testing. Vercel Hobby is restricted to personal/noncommercial use, so use it only for eligible development/testing. An active commercial SaaS requires an appropriate plan or different host. A free user tier does not automatically make a business noncommercial. Clerk and Neon free tiers have provider limits. Do not subscribe to anything until approved.

## 2. Local development (no Neon or Clerk required)

1. Preserve `.env`, `.git`, and database volumes when replacing code. Back up existing SQLite before updating. Never use `docker compose down -v` to upgrade.
2. From the repository root copy `.env.example` to `.env` if it does not already exist. Keep `CAPSULE_ENV=development`, `CAPSULE_AUTH_MODE=legacy`, `CAPSULE_LOCAL_INIT=true`, `DATABASE_URL=sqlite:////data/capsule.db` and `VITE_LOCAL_PREVIEW=true`.
3. Run `docker compose up --build`. The local-only startup path runs Alembic to apply pending SQLite revisions, if any. To opt out set `CAPSULE_LOCAL_INIT=false`, then run `docker compose run --rm backend python -m app.migrate` explicitly.
4. Check `http://localhost:8000/health` (process liveness), then `http://localhost:8000/ready` (read-only schema check). A 503 with `schema_pending` means missing columns/tables. Open `http://localhost:3000` and register.

For non-Docker: install backend requirements, set `DATABASE_URL=sqlite:///./capsule.db`, `CAPSULE_ENV=development`, `CAPSULE_AUTH_MODE=legacy`, `CAPSULE_LOCAL_INIT=true`, run `uvicorn app.main:app --reload` from backend; copy frontend/.env.example to frontend/.env.local, then `npm install && npm run dev` from frontend. Root dotenv is consumed by Compose; bare Uvicorn uses environment variables or explicit `--env-file` with python-dotenv installed. Do not point local dev at the production Neon database.

## 3. Neon one-time schema approval gate

Use a dedicated **empty** database in a Neon development branch first; do not run a bootstrap SQL file against a database containing app or unrelated tables. Review `backend/schema/001_initial_review.sql` and `docs/DATABASE_V09.md` first. The SQL is intentionally non-idempotent, transactional and not executed by any deploy, startup, or script. It is a compatibility schema (14 existing application tables; two new identity columns; JSONB for stored payloads and existing JSON arrays), not the final proposed 10-table hybrid redesign. There is no approved migration from existing PostgreSQL data or automatic SQLite-to-Neon import. After explicit schema approval, run the reviewed SQL once using a direct owner/migration connection in a dedicated empty DB; verify counts/constraints, then grant a separate least-privilege runtime role USAGE on the app schema, SELECT/INSERT/UPDATE/DELETE on its tables, and USAGE on its sequences. Do not grant schema CREATE or use the owner credentials in Vercel. If using the default `public` schema, ensure the runtime role cannot CREATE there through PUBLIC grants. Configure the runtime role and privileges in Neon directly; the file contains no role names, passwords or permission changes. Test in a disposable branch before production. No recurrent production migrations. Future schema changes must be reviewed and applied explicitly. Do not run Alembic against Neon in this release.

## 4. Clerk configuration

Create a Clerk development instance for local/preview testing and a production instance for production. Enable Google as a sign-in/social connection and complete provider/domain/OAuth configuration in Clerk. Enable the desired verification and session policies in the provider. Use the same instance's publishable key and Frontend API URL on both projects. Do not mix a development issuer with a production key. The UI uses Clerk's sign-in modal with the enabled provider options. No custom passwords in production, no copying or matching accounts by email, no Clerk secret key needed for manual JWT verification. The backend verifies signature, issuer, expiration, not-before, session and authorized party (and optional audience); only then maps issuer+subject to an application user. Missing azp is intentionally rejected; use supported browser session flow. A revoked token can remain valid until its short lifetime ends; Clerk handles renewal and sign-out. Account deletion and extension integration are not completed in this release.

## 5. Create two Vercel projects

First reserve the frontend production URL (or custom domain) and backend URL, then configure both projects with the exact values below. Vercel may assign a first production deployment on import: configure envs and review schema before exposing an application. For preview deployments use a separately configured Clerk instance, exact allowed preview origin and isolated Neon branch, never production data; arbitrary preview hostnames are not automatically trusted. Disable public traffic or use a private test workflow until verification.

| Vercel setting | Backend | Frontend | Reason |
|---|---|---|---|
| Root Directory | `backend` | `frontend` | Independent projects from one repo |
| Framework | FastAPI (auto-detect) | Vite | Native build/runtime |
| Install command | Auto (`requirements.txt`) | `npm install` initially | Existing npm lockfile absent; commit generated lockfile after successful install |
| Build command | Leave default/unset | `npm run build` | No migrations in builds; TypeScript + Vite output |
| Output Directory | Leave unset | `dist` | Python function vs static assets |
| Python version | `.python-version` = 3.12 | N/A | Match Docker |
| Region | Choose nearest Neon region in Vercel | CDN | Reduce API/database round trips |

### Backend environment variables (Vercel dashboard)

| Key | Example / value | Why / secrecy |
|---|---|---|
| `CAPSULE_ENV` | `production` | Disallows local auth and SQLite |
| `CAPSULE_AUTH_MODE` | `clerk` | Clerk identity verification |
| `DATABASE_URL` | `postgresql://ROLE:PASSWORD@...-pooler....neon.tech/DB?sslmode=require` | Pooled TLS connection; secret. Copy Neon runtime-role pooled connection string, preserving its query parameters. Never expose to Vite. |
| `CORS_ORIGINS` | `https://capsule-web.example.com` | Exact browser origin, no trailing slash or wildcard. Comma-separated if several explicitly approved origins. |
| `CLERK_ISSUER` | `https://clerk.example.com` | Exact Clerk instance Frontend API URL (token iss); verification keys are retrieved from its JWKS endpoint. Not the API backend or Clerk dashboard URL. |
| `CLERK_AUTHORIZED_PARTIES` | `https://capsule-web.example.com` | Exact expected azp claim, includes all configured CORS origins. |
| `CLERK_AUDIENCE` | unset | Optional; set only if session tokens actually have this audience. |
| `CAPSULE_LOCAL_INIT` | unset/false | Local SQLite-only setting; never initialize production. |

Vercel supplies `VERCEL=1`; code uses this to reject local SQLite and use NullPool with Neon pooling. No JWT_SECRET, SECRET_FILE, CLERK_SECRET_KEY, or direct owner URL is required on deployed backend. Do not expose migration credentials to runtime.

### Frontend environment variables (Vercel dashboard)

| Key | Value | Why |
|---|---|---|
| `VITE_API_URL` | `https://capsule-api.example.com` | Public FastAPI base URL, no `/api` suffix |
| `VITE_AUTH_MODE` | `clerk` | Managed login rather than local legacy form |
| `VITE_CLERK_PUBLISHABLE_KEY` | `pk_live_...` | Public Clerk key from the same production instance |
| `VITE_LOCAL_PREVIEW` | `false` | Disables legacy static preview |

Vite embeds VITE_ variables at build time: they must not contain any private key, database URL or server secret. Redeploy frontend after changing them. Clerk production instance must be properly configured; don't use test keys for real customer deployment.

## 6. File inventory and reasons

| File | Purpose / decision |
|---|---|
| `backend/vercel.json` | Native FastAPI function config for `app/main.py`, 30s maximum duration, excludes tests and review SQL/migrations from runtime function bundle. No build command, rewrite, or migration hook. |
| `backend/.python-version` | Python 3.12, same as Docker; reproducible runtime. |
| `backend/.vercelignore` | Exclude local DBs, secret envs, tests, schema review and migrations from deploy. |
| `backend/.env.example` | Placeholder deploy settings only; explains private configuration. |
| `backend/requirements.txt` | Existing dependencies: FastAPI routes, Uvicorn local ASGI, SQLAlchemy ORM, PyJWT cryptographic verification, email-validator legacy forms, Alembic local-only revisions, psycopg binary driver for PostgreSQL. |
| `backend/app/__init__.py` | Explicit Python package for Vercel import. |
| `backend/app/main.py` | ASGI entrypoint; protected routes, CORS, no-store responses, sanitized DB failures, opt-in local SQLite init. |
| `backend/app/auth.py` | Single authorization dependency; verify Clerk and map trusted identity to internal ID; legacy local sign-in isolated. Idempotent provision uses unique issuer/subject. |
| `backend/app/clerk_session.py` | JWT RS256 verification with cached issuer JWKS and claim checks. |
| `backend/app/models.py` | User identity fields and compatibility ItemPayload type. JSONB on PG, JSON text on SQLite. |
| `backend/app/modules/career/models.py` | Native JSONB variants for structured career arrays, same tables and typed validation. |
| `backend/app/db_config.py` | Runtime engine; TLS for Neon; NullPool on Vercel with Neon pooler, bounded pool locally, 10s connect timeout, disabled prepared statements for pooler compatibility. |
| `backend/app/readiness.py` | Read-only table/column probe at `/ready`; no auto-create. Does not prove permissions or every constraint. |
| `backend/app/migrate.py`, `backend/migrations/versions/0003_external_identity.py` | Explicit SQLite development migration adds nullable identity columns, retaining existing local data. Postgres guard remains. |
| `backend/schema/001_initial_review.sql` | Exact proposed PostgreSQL bootstrap, transaction, no destructive statements, no execution. |
| `backend/schema/generate_review_sql.py` | Offline SQLAlchemy DDL renderer using mock engine; no DB connection. |
| `backend/app/modules/billing/router.py` | Production entitlements resolve mapped account; catalog remains Free/Pro without enforcement. |
| `frontend/vercel.json` | Vite build settings and SPA fallback. |
| `frontend/.vercelignore` | Prevent local envs/build outputs being uploaded. |
| `frontend/src/main.tsx` | Select auth mode; prevent public legacy builds and missing HTTPS API URL. |
| `frontend/src/features/auth/clerk-connection.tsx` | Clerk sign-in gate, account verification, retry state, session-keyed workspace. |
| `frontend/src/app/page.tsx` | Existing UI unchanged visually; uses Clerk fresh tokens for every API request, no manual token storage in managed mode; logout via Clerk. |
| `compose.yaml`, `.env.example` | Local Docker-only SQLite initialization flag and matching auth defaults. |
| `backend/tests/test_v09.py`, `test_local_init.py` | New regression coverage for account provisioning, JSONB conversion, readiness, local-only migration and sanitized errors. |

## 7. Deployment verification

After approved schema setup, verify backend `/health` returns 200, `/ready` returns 200, `/api/v1/billing/plans` returns Free catalog, and `/auth/me` without token returns 401. Open frontend, sign in via Google, create an experience, create a capsule, sign out and back in. Confirm records persist, a second account cannot access them, refresh keeps session, invalid/expired sessions fail, and `/auth/register` and `/auth/login` cannot create local credentials in deployed mode. Confirm `users.password` is NULL for Clerk accounts. Verify `npm run build` and both Vercel deployments before inviting users. Keep private data out of logs.

References (official): https://vercel.com/docs/frameworks/backend/fastapi ; https://vercel.com/docs/functions/runtimes/python ; https://vercel.com/legal/terms ; https://clerk.com/docs/react/getting-started/quickstart ; https://clerk.com/docs/guides/sessions/manual-jwt-verification ; https://neon.com/docs/connect/connection-pooling
