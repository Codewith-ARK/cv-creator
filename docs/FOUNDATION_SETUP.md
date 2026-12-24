> Historical document: any Clerk setup or earlier deployment instructions are superseded by [v0.9.2 Neon Auth deployment](DEPLOYMENT_V092.md). Database approval requirements still apply.

# v0.6.1 setup

This is a complete consolidated source archive. Extract into a separate directory and compare with your checkout before copying or committing. Back up local data and preserve the Compose project name. The `payload/` folder and `apply.py` are no longer needed. Never overwrite a local `.env` or remove a data volume.

## Local SQLite development

Default Compose configuration is local only. It publishes ports on 127.0.0.1 and starts the frontend in local preview mode. Initialize the local SQLite schema explicitly:

```sh
docker compose build backend
docker compose run --rm backend python -m app.migrate
docker compose up --build
```

Backend without Docker: Python 3.12, `pip install -r requirements.txt`, `python -m app.migrate`, `uvicorn app.main:app --reload` from `backend/`. Frontend: Node 22, `npm install`, `npm run build`, `npm run dev` from `frontend/`. The old Next.js pnpm lockfile was removed; generate and commit a current lockfile before deployment. Existing shadcn components are already shipped.

Do not run the legacy server on a public interface. No startup migration occurs. `GET /health` is liveness only, not database or provider readiness. The existing browser extension targets localhost and legacy credentials. If testing it, configure its exact `chrome-extension://ID` in CORS_ORIGINS; never use wildcard CORS. It is not ready for Clerk or distribution.

## Neon and Clerk preflight (not a functional SaaS workspace yet)

1. Create a free development Neon branch and free Clerk development application. Enable Google in Clerk. Configure authorized origins for the actual frontend address.
2. Copy root `.env.example` to `.env` for Docker Compose. Set `CAPSULE_AUTH_MODE=clerk`, `DATABASE_URL` to the Neon pooled URL with TLS, `CLERK_ISSUER` to the exact HTTPS Clerk frontend API domain, `CLERK_AUTHORIZED_PARTIES` and `CORS_ORIGINS` to the exact origins, and `VITE_CLERK_PUBLISHABLE_KEY` to the public key. `CLERK_AUDIENCE` is optional only when tokens have an explicitly configured audience. No Clerk private key is needed for public JWKS verification. For non-Docker development set backend environment variables in the shell and put frontend VITE settings in `frontend/.env.local`.
3. `docker compose build backend` then `docker compose run --rm backend python -m app.db_check` performs only SELECT 1. It does not create tables. PostgreSQL migration commands are intentionally blocked.
4. `docker compose up --build`; sign in through Clerk and check the session preflight. A verified session should show a message that workspace access awaits account schema approval. In Swagger, the session and billing endpoints can be checked using a valid session bearer token. Do not share tokens or put them into files.
5. Verify refresh, sign out, sign in again, invalid token and issuer/origin rejection. Local cryptographic tests are not a live provider integration test. No persistent account mapping is implemented yet; protected legacy routes return 503 in Clerk mode by design.

Official references: https://clerk.com/docs/react/getting-started/quickstart ; https://clerk.com/docs/guides/sessions/manual-jwt-verification ; https://neon.com/docs/connect/connection-pooling

> v0.9 update: this is historical foundation documentation. Follow `DEPLOYMENT_V09.md` for current Vercel, Neon and Clerk configuration. Local Docker enables SQLite initialization; PostgreSQL schema remains review-only.
