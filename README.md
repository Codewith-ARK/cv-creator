# Capsule Hub v0.9.2 — Neon Auth integration

React/Vite + native shadcn, FastAPI/SQLAlchemy, Neon PostgreSQL, Neon managed Better Auth. This complete source bundle is based on v0.9.1. Existing workspace UI, API business logic, pricing catalog and physical application schema are retained.

**Current setup:** [Neon Auth deployment and recovery](docs/DEPLOYMENT_V092.md). Previous Clerk documentation is historical. No production schema changes are executed by startup, deployment, or CI.

## Local development (SQLite, no cloud credentials)

```sh
docker compose up --build
```

Default ports: frontend 3000, API 8000. SQLite initializes only in explicit local development mode. Preserve the named volume and private .env; do not run `docker compose down -v`. If using a previous .env, review it against .env.example first.

## Hosted testing

Use two Vercel projects with roots `backend` and `frontend`. Configure Neon Auth and a matching Neon database branch using the deployment guide. Review `backend/schema/001_initial_review.sql` before any one-time initialization; it is unchanged and intended only for an approved empty app schema. Never run it over an existing schema. Local SQLite accounts and any previously created Clerk accounts are not automatically linked or deleted.

## Verification

Backend: `cd backend`, install requirements and httpx, run `python -m unittest discover -s tests -v`. Frontend: `cd frontend`, `npm install`, `npm run build`. The CI workflows use temporary SQLite and synthetic public frontend variables. Manual deployment smoke tests are read-only. See `docs/VALIDATION.md` for checks and remaining limitations.

Managed auth currently offers Google sign-in. Email/password sign-up, reset and extension OAuth integration remain future work. This is a deployment candidate; real Neon/Google login, browser sessions, Vercel deployment, dependency-backed frontend typechecking and Docker builds require verification.
