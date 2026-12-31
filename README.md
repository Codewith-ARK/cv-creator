# Capsule Hub v1.2 — Atomic Vault refinement

Current release candidate: see [Atomic Vault & product direction](docs/ATOMIC_VAULT_V12.md) and [validation](docs/VALIDATION.md). Deploy the backend before the frontend because this revision adds the read-only `/api/v1/career/library` endpoint. Preserve local environment files and databases. No new dependencies or migrations. The prior Companion remains unchanged and needs live beta testing.

# Capsule Hub v1.1 — Companion & SaaS polish

Core v1.0 baseline is v0.9.9. This private-beta candidate adds Companion and focused authoring UI, account/support/privacy controls and installation pages. See [release and decisions](docs/RELEASE_V11.md), [extension build and beta QA](docs/COMPANION_BETA_V11.md), and [validation](docs/VALIDATION.md). Build with frozen pnpm; from frontend run `pnpm run build:companion` to produce `extension/dist/`. No new environment variables, dependencies or schema migrations. Verify locally before sharing or deploying.

## Historical releases

# Capsule Hub v0.9.9 — Cohesive Document Studio

See [Document Studio refinement and decisions](docs/DOCUMENT_STUDIO_V099.md). Shared responsive resume/letter editor, Sonner notifications, Roboto UI, cleaner document presentation and review-first PDF/DOCX/TXT import. New Sonner and pypdf dependencies require local dependency installation; the Sonner lockfile entry is statically reconciled but not installed here. Backend first, then frontend. No production database or environment changes. See current validation before deployment.

# Capsule Hub v0.9.8 — UI polish and contact validation

See [UI polish, decisions and verification](docs/UI_POLISH_V098.md). Shared headline/email/phone/location fields, unified typography and cooler neutral color tokens, shadcn controls, and shorter motion. One new backend dependency (`phonenumbers`); rebuild backend before frontend. No schema or environment changes. Full local frontend and phone-library QA required.

# Capsule Hub v0.9.7 — Career workspace and Document Studio

Combined v0.9.6/v0.9.7 candidate. See [implementation, decisions and verification](docs/WORKSPACE_DOCUMENTS_V097.md). New features: editable résumé snapshots, revision-aware saves, capsule overrides, cover letters, document templates, PDF via browser print and editable DOCX exports. No physical schema or environment changes. The new Python DOCX dependency requires rebuilding the backend.

## v0.9.5 — Account experience

Managed email/password, OTP verification/recovery, account settings and three-step guided setup are implemented in source. See [account configuration and validation](docs/ACCOUNT_EXPERIENCE_V095.md) before deploying. No new environment variables or database migrations. Full dependency-backed frontend build and live provider tests remain pending.

## Historical v0.9.4 product experience

React/Vite, native shadcn/ui, FastAPI/SQLAlchemy, Neon PostgreSQL and managed Neon Auth. Public marketing website, account entry routes and a workspace overview; no application schema changes. The latest deployment instructions are in [docs/DEPLOYMENT_V093.md](docs/DEPLOYMENT_V093.md); prior release guides are historical. See [v0.9.4 product experience and decisions](docs/PRODUCT_EXPERIENCE_V094.md) for routes, changes and acceptance tests.

## Updating an existing checkout

The repository includes `frontend/pnpm-lock.yaml`; preserve it and use frozen installation with pnpm 10.26.0. Obsolete Clerk/Next and overlay files have been removed from the active source. Do not discard `.git`, private `.env` files, SQLite files or Docker volumes when updating. See the [stabilization handoff](docs/LOCAL_AGENT_HANDOFF.md) and [project review](docs/PROJECT_REVIEW_2026-12-30.md) for context and remaining work.

## Local development

With the lockfile present, `docker compose up --build` starts a local SQLite-backed site at http://localhost:3000 (public landing) and http://localhost:3000/app (workspace) and API at http://localhost:8000. No cloud credentials are required. Only explicitly enabled local SQLite initialization is permitted; production never runs DDL. Do not use `docker compose down -v` on a database you intend to retain.

For native development, see the deployment guide. Frontend uses pnpm 10.26.0 via Corepack, `pnpm install --frozen-lockfile`, `pnpm run dev`. `pnpm run build` runs TypeScript checking and Vite. Backend uses Python 3.12 and requirements.txt; `python -m unittest discover -s tests -v` runs isolated tests (requires httpx).

## Hosted testing

Use two Vercel projects rooted at `backend` and `frontend`. Use FastAPI's native deployment (no custom build command), Vite's normal build, and matching Neon Auth/database branch configuration. Verify `/health`, `/ready`, then actual sign-in and record persistence. Do not apply the review SQL to an existing schema or without explicit approval. Pricing is a read-only free/Pro catalog; no feature gates or paid checkout.

## Validation

Local stabilization checks passed on Node 22.24.0/pnpm 10.26.0 and Python 3.12.14: frozen dependency installation, TypeScript, Vite production build and all 24 backend tests (after the manifest fix). An earlier 23-test baseline also passed on Python 3.14.2. Vite reports dependency-comment and bundle-size warnings. Those results are historical for the supplied baseline. v0.9.4 needs a fresh full frontend build and browser/hosted verification. See [validation](docs/VALIDATION.md) and [decision log](docs/DECISIONS_V093.md).
