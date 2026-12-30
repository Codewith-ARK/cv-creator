# Capsule Hub v0.9.3 - stabilization candidate

React/Vite, native shadcn/ui, FastAPI/SQLAlchemy, Neon PostgreSQL and managed Neon Auth. No product features or application schema changes in this revision. The latest deployment instructions are in [docs/DEPLOYMENT_V093.md](docs/DEPLOYMENT_V093.md); prior release guides are historical.

## Updating an existing checkout

The repository includes `frontend/pnpm-lock.yaml`; preserve it and use frozen installation with pnpm 10.26.0. Obsolete Clerk/Next and overlay files have been removed from the active source. Do not discard `.git`, private `.env` files, SQLite files or Docker volumes when updating. See the [stabilization handoff](docs/LOCAL_AGENT_HANDOFF.md) and [project review](docs/PROJECT_REVIEW_2026-12-30.md) for context and remaining work.

## Local development

With the lockfile present, `docker compose up --build` starts a local SQLite workspace at http://localhost:3000 and API at http://localhost:8000. No cloud credentials are required. Only explicitly enabled local SQLite initialization is permitted; production never runs DDL. Do not use `docker compose down -v` on a database you intend to retain.

For native development, see the deployment guide. Frontend uses pnpm 10.26.0 via Corepack, `pnpm install --frozen-lockfile`, `pnpm run dev`. `pnpm run build` runs TypeScript checking and Vite. Backend uses Python 3.12 and requirements.txt; `python -m unittest discover -s tests -v` runs isolated tests (requires httpx).

## Hosted testing

Use two Vercel projects rooted at `backend` and `frontend`. Use FastAPI's native deployment (no custom build command), Vite's normal build, and matching Neon Auth/database branch configuration. Verify `/health`, `/ready`, then actual sign-in and record persistence. Do not apply the review SQL to an existing schema or without explicit approval. Pricing is a read-only free/Pro catalog; no feature gates or paid checkout.

## Validation

Local stabilization checks passed on Node 22.24.0/pnpm 10.26.0 and Python 3.12.14: frozen dependency installation, TypeScript, Vite production build and all 23 backend tests. The backend suite also passes on Python 3.14.2. Vite reports dependency-comment and bundle-size warnings. Docker/container checks, browser QA, actual Vercel deployment and live Neon sign-in remain unverified. See [validation](docs/VALIDATION.md) and [decision log](docs/DECISIONS_V093.md).
