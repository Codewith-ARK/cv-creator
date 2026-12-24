# Capsule development guidance
Keep this a small personal tool. Prefer native features, existing dependencies and minimal code; do not add a service or abstraction without a concrete need. Preserve authorization, input validation, accessibility and data integrity. Keep UI quiet, compact and consistent: neutral surfaces, one accent, visible focus, semantic labels, keyboard equivalents and explicit error states. No decorative AI branding, gradients or gratuitous animation. Reference: https://github.com/DietrichGebert/ponytail ; https://github.com/tasteskill/tasteskill ; https://vercel.com/design/guidelines .

UI: use semantic shadcn tokens, existing local primitives and next-themes. Avoid hardcoded app surface colors. Keep resume paper white in both modes. Preserve responsive layouts and keyboard focus.

Use official shadcn New York components as distributed. Do not create substitutes, override primitive styles, or add a custom theme. Compose using layout utility classes only. Install missing components with the pinned CLI (see package.json).

## Approved architecture (v0.5)
The v0.4 visual language is frozen. Build incrementally. Career Vault uses category-specific schemas and relational detail tables with shared career entry IDs, separate profile/skill entities, UTC audit timestamps and YYYY-MM career dates. Use Alembic, not create_all(), and preserve all existing user data. Validate cross-user references. Do not edit generated compatibility blocks directly; typed services regenerate them in the same transaction. Keep /auth, /blocks, /capsules and /resumes compatible until their dedicated release. Do not infer missing data during conversion. Use TanStack Query for new server state, React Hook Form and Zod for typed forms, Pydantic as authoritative validation. Keep v0.6 capsules/settings and v0.7 React PDF/dnd-kit outside v0.5. No custom UI primitives. Docker Compose remains the default startup path. Verify real builds and tests; never claim unexecuted checks passed.

## SaaS foundation v0.6
Preserve the visual baseline and progressive disclosure. Use React/Vite, FastAPI, SQLAlchemy, Neon PostgreSQL and Neon managed Better Auth. Never migrate Postgres at startup; do not execute PostgreSQL DDL until the exact schema is approved. Legacy SQLite auth is local development only. No new services or paid dependencies without approval. See docs/ for current scope.

## v0.6.1 update
Use the consolidated source, not overlay scripts. Preserve the existing UI and shadcn primitives; prioritize editing performance, whitespace, and progressive disclosure. Backend pricing is a read-only server catalog; no paid grant, feature gating, persistent subscriptions or external billing until approved. No production DDL or automatic migrations. Do not claim full builds or provider integration without actual verification.

## v0.9 deployment candidate (supersedes earlier release setup)
FastAPI and Vite deploy as two Vercel projects. Keep the existing visual design and pricing catalog. Neon Auth maps verified branch Auth URL+subject to internal user ID. No automatic email-based linking; no password hashes for managed-auth users. Local SQLite may initialize only with explicit development flag, production never runs DDL. The 14-table compatible Postgres bootstrap is review-only and must be approved separately from the final 10-table redesign. Never apply it to nonempty databases. Keep private keys and runtime/migration credentials separate. See docs/DEPLOYMENT_V092.md and docs/DATABASE_V09.md; test provider connections and actual builds before production.

## v0.9.2
Neon managed Better Auth replaces Clerk. Production uses neon mode only; SQLite legacy remains local. Verify EdDSA JWTs with the branch JWKS, exact Auth URL origin for issuer/audience, authenticated role, expiry, and ownership. No anonymous access; no email-based merging. Google sign-in is the first managed-auth flow; email/password and extension OAuth remain deferred. Never expose tokens or database URLs. No new app tables or migration execution in this revision. Use docs/DEPLOYMENT_V092.md as the current source of truth.
