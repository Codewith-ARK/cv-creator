# Capsule Hub v0.6.1 — consolidated foundation

Full source bundle based on the uploaded `cv-creator.zip`. No overlay script is needed. Existing shadcn UI components and theme are retained. This is a development candidate, not a production-ready SaaS.

## Local start (free, no providers)

Keep the same Compose project name if you need your existing local SQLite volume. Do not run `docker compose down -v`.

```sh
docker compose build backend
docker compose run --rm backend python -m app.migrate
docker compose up --build
```

Open http://localhost:3000 and http://localhost:8000/docs. Explicit migration above is SQLite-only; PostgreSQL migration is blocked.

Without Docker: use Python 3.12 and Node 22. In `backend`, create and activate a virtual environment, install `requirements.txt`, run `python -m app.migrate` then `uvicorn app.main:app --reload`. In `frontend`, run `npm install`, `npm run build`, then `npm run dev`. The old pnpm lock described Next.js, so it was removed rather than shipped inconsistent with Vite. Commit the new npm lockfile once installation is verified. No shadcn installation is needed; components are included.

## What is new

- Actual integration of the v0.6 Vite and database foundation into the app, with the duplicate overlay removed.
- Backend plan catalog and free entitlements at `/api/v1/billing/plans` and `/api/v1/billing/me`.
- No paid prices, checkout, feature locks, billing DDL or third-party billing service.
- Lazy Career Vault category queries and batched database list queries.
- Clerk public-key JWT verification, tested with local signed tokens and mocked JWKS; real provider testing still required.
- No production DDL at app startup, and Alembic PostgreSQL migrations remain blocked.

## Before enabling Clerk/Neon

Read [setup](docs/FOUNDATION_SETUP.md) and [database review](docs/DATABASE_REVIEW.md). Clerk mode currently proves identity but deliberately does not provision application accounts or permit access to the legacy workspace. The existing SQLite workflow remains available only in local development mode. No production credentials belong in chat, source code or frontend environment variables.

## Release documentation

- [Source audit](docs/SOURCE_AUDIT.md)
- [Pricing and entitlements](docs/PRICING_MODEL.md)
- [Database review](docs/DATABASE_REVIEW.md)
- [Feature roadmap](docs/FEATURE_ROADMAP.md)
- [Setup](docs/FOUNDATION_SETUP.md)
- [Validation](docs/VALIDATION.md)

No GitHub push, external DB access, payments or provider resource creation occurred while preparing this bundle.
