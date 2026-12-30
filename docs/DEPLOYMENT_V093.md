# v0.9.3 deployment (canonical)

## Preserve the committed lockfile

The repository includes `frontend/pnpm-lock.yaml`, verified with a frozen pnpm 10.26.0 installation. Preserve it. If missing from an older extracted archive, restore it from the matching Git revision; the original v0.9.3 baseline was:

```sh
git restore --source=7106a52cfcacf5dd73600ce9b4347060cd15a93e -- frontend/pnpm-lock.yaml
```

If that commit is unavailable, recover the matching repository history first. Only regenerate a lockfile when intentionally reviewing dependency resolution with the pinned pnpm version, then inspect and commit it. Use frozen installation for normal local, CI, Docker and Vercel builds. Do not manually reconstruct the lockfile.

## Local development

Docker: `docker compose up --build`. Defaults are localhost:3000 for the web app and localhost:8000 for FastAPI. Root `.env.example` documents Compose settings. Keep the data volume. No Neon credentials needed for local SQLite.

Native backend (PowerShell, from backend):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt httpx
$env:CAPSULE_ENV = 'development'
$env:CAPSULE_AUTH_MODE = 'legacy'
$env:CAPSULE_LOCAL_INIT = 'true'
python -m uvicorn app.main:app --reload
```

If shell environment already contains production URLs, open a clean development shell and explicitly set `DATABASE_URL=sqlite:///./capsule.db` first. The code rejects deployed SQLite or legacy auth with PostgreSQL. Native frontend (from frontend):

```sh
corepack enable
pnpm install --frozen-lockfile
pnpm run typecheck
pnpm run build
pnpm run dev
```

Vite dev defaults to local legacy mode. To run the compiled build in local preview, set `VITE_AUTH_MODE=legacy` explicitly in a local `.env.local` or shell when building. Public builds must use neon mode. `VITE_LOCAL_PREVIEW` has been removed.

## Backend Vercel project

Root: `backend`; Framework: FastAPI; Build, Install and Output overrides OFF. The application uses `index:app` with the native Python runtime. Vercel selects `pyproject.toml`, which must declare the runtime packages under `[project].dependencies`; `requires-python` selects Python 3.12. Keep this dependency list identical to `requirements.txt`, which remains the Docker/pip installation path. A regression test checks parity. Remove any old custom Build Command `python -m app.check_deployment` in Vercel settings. The script is optional and dependency-free, not needed in normal deployment. The pyproject build hook is removed.

If a previous deployment reports `ModuleNotFoundError: No module named 'fastapi'`, inspect its Build Logs. The 30 December failure selected a configuration-only `pyproject.toml` and installed no application packages. The corrected manifest declares the existing requirements explicitly. Deploy the corrected commit and confirm the install log includes FastAPI and the other runtime dependencies. Use a fresh build without the previous cache when checking recovery. No custom pip build command is required. See [Vercel's dependency guidance](https://vercel.com/docs/functions/runtimes/python#dependencies).

Configure for the intended deployment environment:

| Variable | Value/purpose |
|---|---|
| CAPSULE_ENV | production; disables local behavior |
| CAPSULE_AUTH_MODE | neon; enables managed authentication |
| CAPSULE_LOCAL_INIT | false or unset (default off); local startup guard |
| DATABASE_URL | Neon pooled connection, TLS required; private |
| NEON_AUTH_BASE_URL | Auth URL for the matching Neon branch |
| NEON_AUTH_JWKS_URL | Same branch Auth URL plus `/.well-known/jwks.json` |
| CORS_ORIGINS | Exact deployed frontend HTTPS origin(s), comma-separated, no slash |

Do not place database credentials in frontend env. No Clerk settings, custom deployment validation flag, or new paid service needed. Optional diagnosis in a configured backend shell: `python -m app.check_deployment` only validates shape; it does not test connectivity. `/ready` verifies existing schema read-only; no automatic DDL. If schema_pending, review the existing SQL in `backend/schema/001_initial_review.sql` against the intended empty database; do not execute until approved.

## Frontend Vercel project

Root: `frontend`; Framework: Vite; normal frozen pnpm install; build `pnpm run build`; output `dist`. The config file records these conventional settings. Node 22 is used in CI/Docker; keep the project Node version consistent. packageManager pins pnpm 10.26.0. Confirm Vercel logs use the intended pnpm version; if hosting selects another version, align it to the pin using the platform-supported package manager configuration, not a non-frozen install.

| Variable | Value/purpose |
|---|---|
| VITE_AUTH_MODE | neon |
| VITE_NEON_AUTH_URL | Same Neon Auth base URL as backend |
| VITE_API_URL | Exact API origin (e.g. https://cv-creator-eta-puce.vercel.app) |

The frontend requires no Clerk key, Neon database URL or secret. `VITE_LOCAL_PREVIEW` and `CAPSULE_CHECK_DEPLOY_ENV` are obsolete. Vite embeds public variables at build time; redeploy after changing them. Build does not require a cloud database or credentials. Incorrect hosted runtime config produces a readable error card.

## Deployment checks

1. Verify both GitHub jobs using the restored lockfile. CI never calls production. Disable stale Vercel overrides, then deploy backend.
2. Open `/health` (200), `/ready` (200 and ready), and `/docs`. Unauthenticated `/auth/me` should be 401. If readiness fails, investigate logs and schema before any DDL.
3. Deploy frontend. Enable Google and the actual frontend trusted origin in Neon Auth; use matching branch. Public OAuth may require your own Google credentials. Test sign-in, refresh, create/edit/retrieve a record, logout; confirm ownership with a second test account on a development branch. Safari/cross-site cookies remain an open integration risk.
4. For failures, use browser console/network, Vercel runtime logs and X-Request-ID. GitHub Actions logs show CI, not live browser/runtime events. Manual smoke workflow can check URLs with `CAPSULE_API_URL` and `CAPSULE_WEB_URL` repository variables; it is optional and read-only.

Do not run production migrations, add tables, switch auth provider again, or add monitoring services to make a build pass. Existing schema and feature scope are unchanged. Historical guides under docs retain earlier decisions but do not define current setup.
