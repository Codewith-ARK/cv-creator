## v1.1 — Companion & SaaS polish candidate

- Baseline: delivered v0.9.9 archive, proposed v1.0 core; reconcile any subsequent local fixes. No production DB, private env, GitHub push, release tag or deployment.
- Backend: `CAPSULE_ENV=development CAPSULE_AUTH_MODE=legacy python -m unittest discover -s tests -v` from backend; 32 discovered, 31 passed, 1 skipped (phonenumbers unavailable). Python 3.13.5 with locally available dependencies, isolated SQLite and mocked identity; not exact production Python 3.12/pypdf pin. New tests cover owner-scoped export, archived records, erasure, support and deletion request ownership/idempotency. Compileall passed.
- Extension: `node --test extension/tests/*.test.js`, 5 passed; Chrome/runtime API mocked. `python extension/tests/test_page_action.py`, 3 passed in real Chromium synthetic in-memory DOM fixtures, including safe matching, duplicate/readonly/sensitive/invalid inputs, stale document and undo. Actual loaded extension, consent and Chrome lifecycle NOT tested. No live ATS tests or compatibility claims.
- Frontend: 57 TS/TSX files (including Vite configurations) syntax/transpilation checks, zero unresolved local imports. JS syntax and JSON/YAML/TOML parse checks passed. Raw native interactive form-control audit outside shared UI components returned no matches. 14 protected baseline files including lockfile, requirements, schema/migrations, env examples and deployment files byte-identical. Full dependency-backed TypeScript check, Vite site build, Companion build and browser visual QA NOT executed: npm registry DNS EAI_AGAIN and pnpm dependencies unavailable. No new dependencies. CI workflow added but not run here. No installable binary packaged.
- Pending before colleague rollout: full frozen dependency installation and builds, exact pinned Python requirements, live Neon connection/revocation and expiry tests, owner isolation using test accounts, actual Chrome installation and safe field checks, responsive authoring UI/accessibility, support/operator process and legal review. Complete the authorized compatibility matrix before any broad support claims. See RELEASE_V11.md and COMPANION_BETA_V11.md.

## v0.9.9 — Document Studio refinement candidate

- Baseline: delivered v0.9.8 ZIP, not any subsequent local modifications. No private environment files included.
- Backend `python -m unittest discover -s tests -v`: 30 discovered, 29 passed, 1 skipped (phonenumbers unavailable), isolated SQLite / mocked authentication on Python 3.13.5. Import tests cover TXT, real generated text PDF, blank PDF, Word paragraphs/tables, size/type rejection, review with no writes, invalid category, account ownership and profile formatting. Follow-up targeted import tests passed including simulated transaction failure rollback. Installed pypdf 5.9.0 differs from deployment pin 7.4.2. Python compilation passed. No Neon contact.
- 51 TypeScript implementation files passed syntax/transpilation and local import resolution. CSS parsed with PostCSS. Raw form-control audit outside components/ui passed. Static package/lock importer specifier match and Sonner snapshot peer resolution passed. Full dependency-backed typecheck and production build NOT executed: npm registry DNS EAI_AGAIN; pnpm absent offline. Manual Sonner lock entry documented; actual frozen install and pinned PDF tests remain gates.
- Chromium CSS fixture (not full React rendering): desktop two-panel layout, A4 ratio, narrow edit/preview toggling via attribute, no horizontal overflow and print-mode preview visibility passed. Actual full application rendering, Google font loading, toast placement, keyboard interaction, multi-page print and live provider/deployment are unverified.
- No schema, migrations, env examples or Vercel settings changed. Existing database and pricing untouched. No GitHub push or deployment. See DOCUMENT_STUDIO_V099.md.

## v0.9.8 — UI polish candidate

- 28 backend tests discovered: 27 passed, 1 skipped (phonenumbers unavailable). No live database contacted. Python compile and 47 TypeScript/TSX transpilation checks passed; full dependency-backed frontend check pending.
- Raw native control/confirmation audit passed outside components/ui. Lockfile, SQL schema, migration scripts and hosting configs unchanged. No production DDL or deployment.
- Registry DNS prevents complete frontend builds and phone-library tests. City API and font requests, browser QA and live integration pending. See UI_POLISH_V098.md.

## v0.9.5 — current release candidate

- Baseline: delivered v0.9.4 archive; no later local validation results supplied.
- Backend unittest suite: 25/25 passed on isolated SQLite with existing installed dependencies, including new profile/experience/education/project/skills/resume onboarding contract test and cross-user rejection. Runtime backend unchanged.
- 42 TypeScript/TSX source files transpiled without syntax errors (not a dependency-backed typecheck).
- Corepack pnpm 10.26.0 download failed with DNS EAI_AGAIN for registry.npmjs.org. Full frontend typecheck/build, exact SDK declarations, browser QA, live Google/email OTP/recovery and Vercel/Neon remain unverified.
- No new dependencies or env variables; lockfile unchanged. No production SQL or deployment. See ACCOUNT_EXPERIENCE_V095.md for operator settings and local agent checklist.

---

# v0.9.4 validation

- Baseline: owner-supplied December 30 archive, including the synchronized pnpm lockfile and verified Python project manifest. Backend source, migrations, SQL, dependencies, lockfile, Vercel settings and environment examples retained byte-for-byte.
- Fresh isolated backend regression execution in available environment: **24 tests passed** (temporary SQLite / mocked provider; no production credentials loaded). Python compilation passed; all 38 TypeScript/TSX implementation files transpiled without syntax errors, marketing CSS parsed with PostCSS, and local alias imports resolved to files.
- Full frontend install, typecheck, Vite build and browser rendering not executed: corepack pnpm is unavailable offline and npm registry DNS is blocked. The local agent must run those gates before deployment. No dependency changes; lockfile retained.
- Hosted OAuth callback, browser session behavior, workspace actions and persistence, Docker and deployment not tested. Historical baseline checks below are not evidence of v0.9.4 success.
- No production DB/provider contacted or schema changes made.

# v0.9.3 validation

## Approved Neon schema initialization — 30 December 2026

The owner explicitly approved applying `backend/schema/001_initial_review.sql` to project `winter-brook-14970582`, branch `main` (`br-green-resonance-bmgi2vpr`), database `neondb`. A read-only preflight found only provider-managed tables under `neon_auth`, with no application tables in `public`. Immediately before execution, the target database/schema and empty public table inventory were checked again.

Applied the exact existing SQL file using the direct connection and its BEGIN/COMMIT transaction. The transaction committed successfully. Post-apply read-only comparison against SQLAlchemy metadata verified all 14 application tables and their required columns, with no missing columns. Provider-managed auth tables were not modified. No account data or test records were inserted.

Live checks against `https://cv-creator-eta-puce.vercel.app` then returned:

- `/health`: HTTP 200, `{"status":"ok"}`.
- `/ready`: HTTP 200, `{"status":"ready"}`.
- `/auth/me` without credentials: HTTP 401, `{"detail":"Sign in required"}`.

This resolves the observed schema_pending response. Authenticated Google sign-in, record persistence, cross-user isolation and runtime-role privileges beyond readiness remain unverified. No Neon Function has been deployed; the Function choice remains pending. Earlier entries recording no live schema execution describe the state before this explicit approval.

## Vercel manifest installation fix — 30 December 2026

The user supplied runtime logs showing `ModuleNotFoundError: No module named 'fastapi'` from `index.py`. Build Logs for commit `c08681e` (Vercel CLI 69.10.0, Python 3.12, uv 0.13.9) confirmed `Installing required dependencies from pyproject.toml...`. That file declared only the entrypoint, while runtime packages were declared solely in requirements.txt. Before the fix, `uv sync --dry-run --python 3.12` resolved no application packages. Previous pip installations from requirements.txt missed this deployment path.

Correction: add standard project metadata, Python 3.12 constraint and the same seven existing runtime requirements to pyproject.toml; retain the native Vercel entrypoint and no custom install/build commands. Added `tests/test_dependency_manifest.py` to ensure the runtime dependency lists stay equivalent.

Post-fix checks:

- Fresh Python 3.12.14 installation from the corrected pyproject alone: `uv sync --project .venv/vercel-manifest-check --python 3.12` passed and installed FastAPI plus the other declared packages. The check directory contains a copy of the manifest and a fresh isolated environment; its generated uv.lock remains ignored inside `.venv`. requirements.txt was not used for this installation.
- Added httpx only to that test environment, then imported `index:app` with synthetic hosted configuration and database connections explicitly blocked. `/health` returned 200, unauthenticated `/auth/me` returned 401 and the public catalog returned 200. No database/provider was contacted.
- Full regression suite in the manifest-installed environment: **24 tests passed** using temporary SQLite and ResourceWarning promoted to errors. Python compileall and dependency consistency checks passed. Full test output: ignored `backend/.venv/vercel-manifest-tests.log`.
- Frontend frozen installation, typecheck and production build passed on Node 22.24.0/pnpm 10.26.0. Existing transitive dependency-comment and bundle-size warnings remain non-failing.
- Existing requirements, frontend lockfile, schemas and migration revisions are unchanged. No production deployment, DDL or provider configuration changes were performed. A fresh Vercel deployment of the corrected commit is still required to verify the hosted fix.

## Stabilization implementation — 30 December 2026

Work is on `stabilization/v093`; pre-existing user changes were preserved. Removed 20 unchanged tracked historical files identified by LOCAL_AGENT_HANDOFF.md, including the obsolete Clerk component causing TS2307. Kept the tracked lockfile, managed Neon Auth, `next-themes`, schema/models, migration revisions and document data contracts.

Fixed `PermissionError: [WinError 32]` by closing SQLite backup/test connections explicitly in `app/migrate.py` and `tests/test_migration.py`, then disposing the shared test engine before temporary-directory cleanup at process exit in `tests/test_api.py`. The existing migration test still checks backup contents, preserved records and repeated migration execution. Corrected current setup/history pointers and local-only extension guidance without changing the visual design.

Executed after the fixes:

| Command/check | Result |
|---|---|
| Node 22.24.0, pnpm 10.26.0: `pnpm install --frozen-lockfile` (`CI=true`) | Passed; tracked lockfile unchanged |
| Node 22.24.0: `pnpm run typecheck` | Passed; the original TS2307 is resolved by removing obsolete source, with no compiler exclusions or Clerk dependency |
| Node 22.24.0: `pnpm run build` | Passed; 1,960 modules transformed and production `dist` generated |
| Python 3.12.14: fresh `uv venv --python 3.12 .venv/py312`, `uv pip install --python .venv/py312/Scripts/python.exe -r requirements.txt httpx` | Passed; application requirements unchanged |
| Python 3.12.14: `python -W error::ResourceWarning -m unittest discover -s tests -v` | **23 tests passed**; no locked-file cleanup failures or ignored-exception tracebacks |
| Python 3.14.2: same full suite with ResourceWarning promoted to errors | **23 tests passed**; confirms the previously failing Windows runtime is fixed too |
| Python 3.12.14: `python -m compileall -q app index.py`; `uv pip check --python .venv/py312/Scripts/python.exe` | Passed; all 30 installed packages compatible |
| `git diff --check`; lockfile/schema/model/migration-revision diff checks | Passed; protected data/schema files unchanged |

Frontend commands used `npm exec --yes --package=node@22 -- corepack pnpm@10.26.0 ...` to run the project's supported Node version without replacing the system Node installation. Python 3.12 is in an ignored development environment; no new runtime dependency or project environment variable was introduced. Full backend outputs are in ignored `.venv/stabilization-tests312.log` and `.venv/stabilization-tests314.log`.

Vite emitted non-failing Rollup warnings about comment annotations in transitive Zod 4 code and a JavaScript chunk above 500 kB (778.45 kB, 237.14 kB gzip). No warning thresholds, typechecks or dependency checks were disabled. Bundle profiling/code splitting remains a measured performance follow-up, not a failed build.

Backend tests explicitly used development/legacy mode, initialization off, temporary SQLite and mocked provider transport. Docker is unavailable on PATH; Docker builds and container smoke tests remain pending. Browser rendering/accessibility, GitHub Actions, PostgreSQL, hosted Google sign-in/cookies and Vercel deployment remain unverified. No production database/service was contacted, no schema changed, and no deployment or Git push occurred.

## Local project review — 30 December 2026

Current-checkout evidence below supplements the historical environment results. See [project review and TODOs](PROJECT_REVIEW_2026-12-30.md). Existing application/configuration changes were preserved; no proposed cleanup or feature fix was applied during the review.

- Windows environment: Node 24.15.0 and Python 3.14.2; supported Node 22/Python 3.12 checks remain pending. Docker was unavailable on PATH.
- Actual frontend installation passed with `CI=true` and `corepack pnpm@10.26.0 install --frozen-lockfile`. The tracked lockfile was accepted and is unchanged. An initial unqualified install aborted on noninteractive modules-directory recreation; the explicit pinned invocation resolved that tooling issue without disabling frozen checks.
- `corepack pnpm@10.26.0 run typecheck` and `corepack pnpm@10.26.0 run build` both failed at `src/features/auth/clerk-connection.tsx(2,58): error TS2307: Cannot find module '@clerk/react' or its corresponding type declarations.` This is the obsolete file identified by LOCAL_AGENT_HANDOFF.md; Vite bundling was not reached. Proposed correction: verify/remove the obsolete tracked file as part of the documented cleanup, then rerun the standard checks. No source exclusion or Clerk dependency was added.
- Created ignored `backend/.venv`; actual `python -m pip install -r requirements.txt httpx` passed. `python -m pip check` and `python -m compileall -q app index.py` passed.
- Backend suite ran with explicit `CAPSULE_ENV=development`, `CAPSULE_AUTH_MODE=legacy`, `CAPSULE_LOCAL_INIT=false`, and no Vercel deployment marker: **23 tests run, 22 passed, 1 error**. `test_adopt_existing_v04` errored on temporary-directory cleanup with `PermissionError: [WinError 32]` for open `legacy.db`; another temporary `test.db` cleanup error occurred at interpreter exit. Review explicit SQLite connection closure in `tests/test_migration.py` / `app/migrate.py` and engine/fixture cleanup in `tests/test_api.py`. No fix or post-fix rerun is claimed. Full local output is in ignored `backend/.venv/review-tests.log`.
- Tests used temporary SQLite and mocked provider transport. No live PostgreSQL database, production service or provider was contacted. No DDL approval, deployment or Git push occurred. Browser/OAuth, Docker, GitHub Actions and live Vercel/Neon checks remain unverified.

## Historical archive-environment results

- Verified correspondence of the 111 source files in previous archive with the current GitHub baseline (normalized Git blob hashes). Additional stale files identified and excluded. Existing tracked lockfile inspected but not transferred.
- 23 backend unittest cases passed using installed local Python dependencies and isolated SQLite. Includes new dependency-free config check using `python -S`, positive and negative configuration and secret redaction. Existing ownership, provisioning, JWT, pricing, readiness, migration safeguards and data tests retained.
- Python compileall completed for `app` and `index.py`.
- No PostgreSQL or remote provider was contacted. SQL schema, models, existing migrations, pricing catalog and document/career business logic unchanged.

## Historical pending handoff (superseded by current results above)

- Restore actual `frontend/pnpm-lock.yaml` from current repository, install using pnpm 10.26.0 and verify frozen lockfile compatibility.
- Full TypeScript, Vite production build, Docker integration and GitHub Actions run.
- Live Vercel deployment, Neon readiness, Google OAuth, refresh/logout, data persistence, browser cookie behavior.

The container could not clone GitHub (DNS unavailable) and has no pnpm installed. No dependency-backed frontend build is claimed. Backend tests used available installed dependencies on Python 3.13, not a new isolated Python 3.12 installation. Tests emitted SQLite ResourceWarnings on 3.13, which did not fail the suite; investigate locally if they persist. No database schema modifications or pushes executed.

## v0.9.7 combined candidate

- `CAPSULE_ENV=development CAPSULE_AUTH_MODE=legacy python -m unittest discover -s tests -v`: 26/26 passed (disposable SQLite, generated DOCX read back with python-docx, snapshot/override/revision/ownership and legacy tests).
- TypeScript transpileModule: 43 source files, no syntax diagnostics. This is not a full typecheck.
- Corepack pnpm@10.26.0 retrieval failed: EAI_AGAIN registry.npmjs.org. Dependency-backed build, browser, hosted auth and Neon integration pending.
- Existing physical schema/migrations unchanged. No production DB or deployment used.

## v1.2 — 2026-12-31

- Based on v1.1 delivered archive, not a later local checkout.
- `python -m unittest discover -s tests -v`: 33 tests run, 32 passed, 1 skipped (phonenumbers unavailable). Includes new grouped-library authorization, active/archived partition, legacy/answers separation, conversion originals, generated block mapping, and résumé assembly test. Temporary local SQLite, not production.
- `node --test tests/vault-library.test.cjs` (using available global TypeScript): 3 passed, covering counts, search and selection mapping.
- Strict standalone `tsc --strict --target ES2020 --module commonjs --skipLibCheck --noEmit src/features/career/library-model.ts src/features/career/fields.ts`: passed after correcting a typed empty-array assertion. Full source transpilation syntax check: 57 TS/TSX files passed. Not a full project typecheck.
- npm ping with retries disabled: EAI_AGAIN DNS error. Frozen dependency install, full typecheck/Vite and Companion builds, browser rendering, cache/network timing and live Neon remain unverified. No external ATS tests or production deploys.
- No new dependencies, lockfile edits, migration/schema changes or extension changes. Version metadata bumped to 1.2.0 for API/web; extension stays at 1.1.0. See ATOMIC_VAULT_V12.md for scope/limitations.
