# Capsule v0.5 — Structured Career Vault

Capsule is a local-first professional information workspace. This release extends v0.4; it does not replace the existing capsule, resume or Chrome extension workflows.

## Run

Install Docker Desktop. From the extracted `capsule/` directory:

```sh
docker compose up --build
```

- App: http://localhost:3000
- API: http://localhost:8000/docs
- Stop: `docker compose down`

The named volume stores SQLite and the generated JWT key. Never run `docker compose down -v` unless you intend to delete all local data. The first frontend build requires access to npm and the official shadcn registry. Its CLI installs the unmodified New York components, including Tabs. No custom component implementations are shipped in this archive.

## Upgrade from v0.4

1. Stop v0.4 (`docker compose down`, without `-v`). Keep the old source and database.
2. Use the same Compose project name as before so the existing named volume is reused. If the previous folder was called `capsule`, that is normally the project name. If it differed, use `docker compose -p OLD_PROJECT_NAME up --build`.
3. Start v0.5. Alembic adopts the existing `users` and `items` tables and adds the new career tables. Before the initial upgrade of an existing file, the application creates `capsule.db.v04-backup` next to the database. Existing IDs and JSON payloads remain intact.
4. Open Career Vault > Needs review. Convert an old entry by completing the missing fields yourself. No employment dates, qualifications or company details are guessed. The original payload is retained in the database and visible as a read-only converted original. Unconverted entries remain accessible to existing collections. For an existing profile already linked to a different old personal block, keep the other original in Needs review rather than merging it automatically.
5. Verify existing capsules and resumes. Structured entries generate compatibility blocks using the same ID when converted; new entries obtain their own compatibility block IDs.

For rollback, stop v0.5, preserve a copy of the current database and JWT key, restore the `.v04-backup` file over the database, and start the original v0.4 source with the same volume. Restoring the backup discards changes made since migration. Downgrade commands intentionally refuse destructive schema rollback. See the backup file before attempting this procedure. Backups contain personal information; protect them like the database itself.

## Career Vault workflow

- Personal: professional name, summary, contact information and links (separate from login identity).
- Experience: title, employer, dates, current status, workplace, responsibilities, achievements and linked skills.
- Education: qualification, institution, dates, grades and activities.
- Skills: named groups, individual skills, proficiency and optional usage dates; select them from relevant records.
- Projects: role, project type, dates, status, achievements, links and technologies.
- Certifications: issuer, issue and expiry dates, credential details.
- Languages: language and proficiency.

Archive and restore typed career entries without deleting their compatibility blocks. Existing legacy capsules/resumes can continue to reference them. The old collection picker still exposes compatibility blocks, including archived ones, until v0.6. The old extension continues reading Personal block labels; no ATS matching enhancements are included.

## Architecture

- `backend/app/modules/career/`: SQLAlchemy models, Pydantic schemas, service helpers, FastAPI controllers.
- `backend/migrations/`: Alembic revisions `0001_legacy` and `0002_career`.
- `frontend/src/features/career/`: field definitions and category-specific views/forms, TanStack Query, React Hook Form and Zod.
- Existing account, legacy collection and extension contracts remain in place. The old workspace shell is retained, not rewritten.
- Common integer career-entry ID + typed detail tables; profile and skill groups have separate identities; relational skill associations.
- Dates are YYYY-MM (no invented day); system timestamps are stored as UTC. Pydantic validates dates, current status, URLs and user ownership. SQLite foreign keys are enabled on connection.
- Structured data is authoritative. Compatibility blocks are generated server-side in the same transaction. The legacy write/delete APIs reject direct edits to generated blocks. Original legacy payloads are retained in `legacy_entry_links`.

New APIs: `/api/v1/profile`, `/api/v1/profile/links`, `/api/v1/career/entries`, `/api/v1/career/{experiences,educations,projects,certifications,languages}`, `/api/v1/skill-groups`, `/api/v1/skills`, `/api/v1/career/legacy`, `/api/v1/career/converted-originals`, `/api/v1/career/archived`. Typed career creation requests are documented in Swagger. Partial updates merge with stored values before server-side validation. Legacy `/auth`, `/blocks`, `/capsules`, `/resumes` remain supported.

## Develop separately

Backend (Python 3.12 recommended):

```sh
cd backend
python -m venv .venv
# Activate the venv using the appropriate command for your shell.
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Frontend:

```sh
cd frontend
npm install
npm run ui:install
npm run dev
```

API defaults to localhost:8000. `NEXT_PUBLIC_API_URL` can override it at build time; `CORS_ORIGINS` sets permitted web origins. The extension continues to target localhost. Install via Chrome Developer mode > Load unpacked > `extension/`.

## Verification

Backend: `cd backend`, install `httpx`, run `python -m unittest discover -s tests -v`. Tests cover legacy workflow, structured workflow and populated database migration. Frontend: after installing dependencies and registry components, run `npm run build`. Extension: `node --check extension/popup.js`.

Authoring checks passed: 3 unittest cases with multiple API/migration assertions, Python compilation, 7 TypeScript/TSX syntax transpilation checks, extension JS syntax. Tests used locally installed Python 3.13, FastAPI 0.128.2, SQLAlchemy 2.0.50, Alembic 1.18.4 and PyJWT 2.13.0; the Docker dependency set was not separately installed or tested. npm registry DNS was unavailable and the npm cache was empty. Full frontend type checking, production build, official registry installation, browser visual testing and Docker integration remain unverified. This is a development release candidate, not a fully validated release.

## Scope / deferred work

v0.6: redesigned Role Capsules, account settings, avatars and further modularization of the old shell/auth/collections. v0.7: React PDF, proper dnd-kit editor, document snapshots and overrides. Current Resume Studio still uses the original browser print mechanism. Skill group rename and individual skill CRUD are implemented; group deletion is deferred to avoid invalidating legacy collections. Full-text search and avatar upload are not included. The extension is unchanged. No commercial infrastructure or external AI service. Local use only; public deployment requires security hardening.
