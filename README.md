# Capsule Hub v0.9 - Deployment & authentication candidate

Full source based on v0.6.1. React/Vite + native shadcn, FastAPI/SQLAlchemy, Neon PostgreSQL, Clerk. No changes to the existing visual design or pricing restrictions. Existing Career Vault/capsules/resumes and legacy local browser extension remain. See [deployment guide](docs/DEPLOYMENT_V09.md) for every environment variable, file and provider setup. See [schema review](docs/DATABASE_V09.md) and [exact review SQL](backend/schema/001_initial_review.sql) before any Neon schema change. This interim compatibility schema is not the final proposed ten-table redesign.

## Local Docker (free, no cloud credentials)

Copy `.env.example` to `.env` if you don't have one. Keep local SQLite/legacy auth. Back up the existing database before upgrade, then run:

```bash
docker compose up --build
```

- Web: http://localhost:3000
- API: http://localhost:8000/health
- Schema readiness: http://localhost:8000/ready

`CAPSULE_LOCAL_INIT=true` permits local SQLite-only initialization. If disabled, run `docker compose run --rm backend python -m app.migrate` explicitly. Never delete the data volume. Never run SQLite migrations against Neon; production startup/build performs no DDL.

## Vercel deployment

Create two projects from the same repo, root directories `backend` and `frontend`. Review the SQL first. Configure Clerk Google login and Neon pooled runtime credentials; do not put secrets in Git or frontend envs. See docs/DEPLOYMENT_V09.md for exact steps and placeholders. Commercial Vercel deployment may require a paid plan; use eligible noncommercial development/preview only until funding is approved.

## Verification

Backend: `cd backend`, install requirements and httpx, then `python -m unittest discover -s tests -v`. Frontend: `cd frontend`, `npm install`, `npm run build`, `npm run dev`. The actual checks and remaining limitations are in `docs/VALIDATION.md`. The current extension still targets legacy local auth and is not connected to Clerk. Document Studio snapshots/custom fields and final data model are not complete. No live production deployment or migration is claimed.
