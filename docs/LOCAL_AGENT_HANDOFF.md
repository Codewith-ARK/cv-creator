# Local agent handoff: v0.9.3 stabilization

Update, 30 December 2026: the tracked lockfile is present and the unchanged obsolete files listed below have been removed on the stabilization branch. The original archive instructions are retained as handoff context; current verification results are in [VALIDATION.md](VALIDATION.md). Preserve any user changes when applying this guidance elsewhere.

Work on a local branch from the current repository and review `git status` first. Preserve user changes, `.git`, private `.env` files, existing DB files and Docker volumes. This archive is a clean source snapshot except for the missing existing pnpm lockfile. Do not delete `frontend/pnpm-lock.yaml`: preserve the current tracked version or restore it from `7106a52cfcacf5dd73600ce9b4347060cd15a93e`.

The ZIP excludes these obsolete files/directories present in the audited GitHub tree. Remove them from the working tree only after verifying that they are the old tracked copies, not user-created changes. Merely overlaying the ZIP will leave the old build failure:

- `frontend/src/features/auth/clerk-connection.tsx`
- `backend/app/clerk_session.py`
- `frontend/next-env.d.ts`
- `payload/`, `apply.py`, `README-FIRST.md` (old overlay machinery)
- `tests/test_foundation.py` at repo root (old duplicate; backend/tests/test_foundation.py is authoritative)

Review remaining references to `@clerk/react`, `next/`, `NEXT_PUBLIC_`, `CAPSULE_CHECK_DEPLOY_ENV`, and `VITE_LOCAL_PREVIEW`. Historical docs can retain context; active code and configuration should not reference old providers or build flags. Keep `next-themes` (framework-independent theme library), managed Neon auth, original UI and business logic. No schema changes or live production connections. Avoid unnecessary refactors.

## Execute and report

```sh
cd frontend
corepack enable
pnpm --version
pnpm install --frozen-lockfile
pnpm run typecheck
pnpm run build
cd ../backend
python -m pip install -r requirements.txt httpx
python -m unittest discover -s tests -v
python -m compileall -q app index.py
```

Run backend tests with `CAPSULE_ENV=development`, `CAPSULE_AUTH_MODE=legacy`, `CAPSULE_LOCAL_INIT=false` in a clean environment without production credentials or `VERCEL`. Test modules initialize temporary SQLite only. If lock mismatch occurs, diagnose the exact specifier and regenerate once if needed; commit the regenerated file, then verify frozen install again. Do not disable type checking or delete a needed dependency. If Corepack fails, use the same pinned pnpm version through the official installation method. Validate Docker build after restoring lockfile if Docker is available.

For each error: record command, exact output, affected file, minimal correction, and rerun result in `docs/VALIDATION.md`. Report all unverified checks, and update the decision log if introducing any unconventional setup or configuration. No GitHub push or live database schema changes without explicit instruction. First confirm build success, then deployment and live Google auth on the intended Neon branch.
