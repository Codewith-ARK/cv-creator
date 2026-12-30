# v0.9.3 decision log

## Vercel dependency-manifest correction — 30 December 2026

The deployment of `c08681e` used Vercel CLI 69.10.0 and logged `Installing required dependencies from pyproject.toml...`, then failed at runtime importing FastAPI. The selected file contained only `[tool.vercel]` and no project dependencies. A local pre-fix `uv sync --dry-run --python 3.12` likewise resolved no application packages. The earlier requirements.txt-only installations did not exercise this manifest selection and therefore missed the deployment defect.

Added standard `[project]` metadata, the existing Python 3.12 constraint, and exactly the runtime requirements already used by Docker/pip to `backend/pyproject.toml`. Retained the native `index:app` entrypoint and no custom build/install hooks. A regression test keeps the two dependency manifests equivalent. There are no new application packages, schema changes or provider changes. Live Vercel deployment must be verified separately after the corrected commit is deployed.

## Local stabilization follow-up — 30 December 2026

- Completed the documented removal of unchanged tracked Clerk, Next declaration and overlay files. Kept managed Neon auth, `next-themes`, the pnpm lockfile, API contracts, schemas and existing user edits.
- Explicitly close SQLite backup/test connections and dispose the shared test engine before temporary-directory cleanup. SQLite connection context managers manage transactions but do not close handles; Windows exposed the resulting locked-file failures. The shared fixture is cleaned at process exit because other test modules import and use it throughout the suite.
- Updated current lockfile guidance and historical-document pointers. The next milestone is stabilization and hosted verification; the broader document beta remains future work. No schema direction or data-transfer decision is implied.
- Node 22/Python 3.12 validation uses temporary development tooling, not new application dependencies. No paid service, environment flag, migration or deployment was added. See VALIDATION.md for executed results and pending integration checks.

## Baseline and scope

Current GitHub main at audit: `7106a52cfcacf5dd73600ce9b4347060cd15a93e` (24 Dec 2026). The 111-file v0.9.2 source archive matches the corresponding GitHub files after CRLF-to-LF normalization (aggregate comparison of sorted Git blob hashes). GitHub additionally contains obsolete overlay files, an old Clerk component, an old Next type declaration, a redundant root test, the pnpm workspace configuration and updated lockfile. The latest CI frontend failure is TS2307 in the obsolete Clerk component. Latest backend job passed. No source has been pushed or production accessed.

## Changes and reasons

| Change | Decision and reason |
|---|---|
| Stale Clerk and overlay files | Excluded from the clean archive. Local checkout must actually delete them, not merge on top of them. No replacement authentication architecture. |
| `backend/pyproject.toml` | Removed `[tool.vercel.scripts] build`. The custom hook caused SQLAlchemy import failure. Keep explicit `index:app` entrypoint so Vercel serves the existing diagnostic wrapper; no custom build. |
| `app/deployment_config.py` | Use Python standard library URL parsing for shape validation only. Runtime SQLAlchemy still handles actual connection. No network or DB changes. |
| `app/check_deployment.py` | Optional support command retained for diagnosing environment names and compatibility with an old dashboard override. Not called by build. Tested with `python -S`. |
| `frontend/vite.config.ts` | Removed custom build-time env preflight and `CAPSULE_CHECK_DEPLOY_ENV`. Standard Vite plugin, alias and port configuration. Authentication configuration is checked in the running app, not during compilation. |
| `frontend/src/main.tsx` | Removed `VITE_LOCAL_PREVIEW` switch. Explicit legacy mode is accepted only on loopback (dev defaults to legacy; compiled artifacts require explicit mode). Keep readable runtime errors and origin-only HTTPS URL check for hosted API. No authentication bypass. |
| pnpm | Standardize local, Docker, CI and Vercel on pnpm; pin known supported 10.26.0 via packageManager and Corepack. Existing lockfile is version 9.0 and contains Neon 0.9.0; no dependency specifiers changed. Verify actual frozen install with pinned version locally. Do not hand-edit lock. |
| `pnpm-workspace.yaml` | Preserve repo's existing `allowBuilds: esbuild: true`. This is an explicit build-script allowance for Vite's esbuild binary, not permission for all dependency scripts. pnpm 10.26 introduced this setting. |
| Docker | Replace npm fallback with frozen pnpm install. Remove arbitrary sidebar-file existence check. Preserve Nginx static serving, local ports, and backend volume. Add backend .dockerignore to exclude secrets, DBs and caches from build context. |
| GitHub Actions | Same ordinary backend tests and frontend build; remove synthetic deployment environment and npm fallback. Corepack enables pinned pnpm. No production credentials, deployment triggers beyond existing verification, or schedules. Manual smoke workflow retained. |
| Version | API and package version bumped to 0.9.3. |
| Documentation | New canonical guide and agent instructions. Prior docs retained for history and feature/schema reviews; do not follow outdated Clerk, npm or preflight instructions. |

## Intentional exceptions to defaults (retained)

- `backend/index.py`: explicit Vercel app entrypoint wraps bad configuration/import errors in a safe 503 and logs names/frame locations; justified by previous generic 500 failures. Direct local Uvicorn loads `app.main:app`. This is not a second service.
- `CAPSULE_ENV`, `CAPSULE_AUTH_MODE`, `CAPSULE_LOCAL_INIT`: enforce separation of local SQLite and hosted Neon. Explicit initialization is allowed only in local development; no production DDL. These are safety boundaries, not build flags.
- `NEON_AUTH_BASE_URL`, `NEON_AUTH_JWKS_URL`: managed provider config. Verify keys belong to the same branch and preserve exact JWT claim validation. Existing issuer/subject mapping is unchanged.
- Explicit CORS origins, HTTPS in hosted mode, JWT verification, no-store and redacted request logs: retained security requirements. Never log tokens, database URLs, private CV data, or secrets.
- `backend/vercel.json` function duration and excluded local/test/schema files: existing deployment limits. `frontend/vercel.json` Vite build and SPA rewrite, Nginx local fallback: ordinary host-specific SPA settings.
- Local SQLite compatibility, typed career tables, legacy generated blocks, and reviewed PostgreSQL SQL are kept to avoid changing business logic or data. Final schema consolidation, document snapshots, and extension OAuth are separate milestones.
- Read-only `/health` and `/ready` and manual smoke checks: existing deployment diagnostics, no automatic migration or database traffic during CI. `/ready` is an explicit database probe and should not be polled unnecessarily.

## Known limitations

The container cannot directly clone GitHub or transfer the current lockfile, and pnpm/npm registry access is unavailable. The ZIP intentionally excludes the lockfile rather than fabricating one. Preserve the tracked file from your current checkout or restore from the specified baseline. Full typecheck, Vite bundle, Docker and Vercel deployment remain pending; no live Neon sign-in or SQL execution performed. The prior schema is unchanged. Legacy auth and browser extension are not production auth substitutes.

## References

- https://github.com/Codewith-ARK/cv-creator/actions/runs/51581050384
- https://vercel.com/docs/frameworks/backend/fastapi
- https://pnpm.io/blog/releases/10.26
