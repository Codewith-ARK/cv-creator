# Capsule Hub v0.6 — foundation overlay (development candidate)

This is a source overlay for the exact Git baseline `4de9e26d078d7a9f982fa7c2a7b101202e8b46b0` of https://github.com/Codewith-ARK/cv-creator. It is **not** a full repository archive. The original UI and business logic remain in your checkout; the overlay adds/patches the files needed for Vite, safe DB connectivity, and Clerk session verification. The build environment could read GitHub files but could not clone the repository or install new packages, so no full app build or real provider integration is claimed.

## Apply on Windows or Linux

Keep this bundle outside your repository. On a clean checkout of the exact baseline, run the following from the extracted bundle folder (replace path):

```powershell
python apply.py "C:\projects\cv-creator"
python apply.py "C:\projects\cv-creator" --apply
```

First command is dry-run; second writes source only. The script refuses a mismatched commit, dirty checkout, unexpected source fragments or existing untracked target files. Review `git diff` and newly created files. It performs no GitHub writes, network operations or SQL. Back up local data before changing Compose project names or volumes. Do not run `docker compose down -v`.

## Local SQLite regression path (no provider setup)

```powershell
# from the repository root after applying
# Existing named volume is reused if Compose project name is unchanged.
docker compose build backend
docker compose run --rm backend python -m app.migrate
docker compose up --build
```

The explicit migration command is for **local SQLite only**. It can create or update the local database; the PostgreSQL path is blocked. The old SQLite workflow and tests are retained. Open http://localhost:3000 and http://localhost:8000/docs. The original browser extension still uses legacy login and localhost; for local development you may add its exact `chrome-extension://ID` origin to `CORS_ORIGINS`. It is not authorized for Clerk-mode workspace access yet. Keep legacy mode strictly on localhost; never deploy it publicly.

For local development without Docker, use Python 3.12 and Node 22. From backend install `requirements.txt`, explicitly run `python -m app.migrate` in legacy mode then `uvicorn app.main:app --reload`. From frontend run `npm install`, `npm run ui:install` once (review generated components), `npm run dev`. Commit generated official shadcn component sources and lockfile after reviewing them; do not overwrite an established theme. The existing Next layout is retained only as a reference and excluded from the Vite typecheck. Vite uses port 3000 to preserve local CORS conventions.

## Neon and Clerk verification (no application schema writes)

1. Create a free Neon project and a separate development database or branch. Copy its pooled URL into root `.env` as `DATABASE_URL`. Do not post the URL in chat or commit it.
2. Create a Clerk development application, enable Google sign-in in its dashboard, and copy the publishable and secret keys locally. Configure the exact frontend origin. Use the issuer from Clerk's frontend API domain, e.g. `https://example.clerk.accounts.dev` (your actual value).
3. Copy `.env.example` to `.env`, set `CAPSULE_AUTH_MODE=clerk`, `VITE_CLERK_PUBLISHABLE_KEY`, `CLERK_SECRET_KEY`, `CLERK_ISSUER`, and `CLERK_AUTHORIZED_PARTIES` (comma-separated exact origins). Keep `CORS_ORIGINS` consistent. No password or private key belongs in a VITE variable. For non-Docker dev, set backend environment variables in your shell and put VITE values in `frontend/.env.local`.
4. From repo root: `docker compose build backend`; then `docker compose run --rm backend python -m app.db_check`. The command only runs `SELECT 1` against the configured DB, no application table access. It may consume provider quota. Do not run `app.migrate` against Neon.
5. Run `docker compose up --build`, open http://localhost:3000, sign in via Clerk and confirm session verification. Refresh, sign out, sign back in; confirm missing/invalid bearer tokens get rejected. This is deliberately an auth preflight UI, not a full workspace. Clerk mode disables all legacy account and career data access until the approved mapping/schema is implemented. No fake or temporary user is created.

## Checks and limitations

- The overlay uses a bounded SQLAlchemy connection pool and psycopg; no automatic schema migration, and no broad wildcard Chrome extension CORS.
- Clerk SDK restricts session token type, checks configured issuer, authorized party, session id and user subject. SDK/network errors fail closed. The session endpoint has no app data access and no account provisioning.
- Vite, Docker static build and Clerk auth preflight are implementation candidates pending local install and testing. Dependency ranges need a generated and reviewed lockfile. The existing frontend may surface type/build issues once the registry components are installed.
- `python -m unittest discover -s tests -v` from backend exercises existing legacy tests after the overlay modifies their temporary DB setup; `npm run build` from frontend runs TypeScript and Vite checks. Neither full suite was executed here.
- Production release, final JSONB schema, Clerk user mapping, extension integration, PDF/DOCX and migration of legacy data are deferred. `docs/DATABASE_REVIEW.md` is a proposal only. `docs/FEATURE_ROADMAP.md` records core and future features.
- No production DB accessed, no migration run against Neon, no commit pushed, and no paid service enabled.

Official references: https://clerk.com/docs/react/getting-started/quickstart ; https://clerk.com/articles/how-to-add-authentication-to-a-python-backend ; https://neon.com/docs/connect/connection-pooling ; https://neon.com/docs/introduction/plans .
