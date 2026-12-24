> Historical document: any Clerk setup or earlier deployment instructions are superseded by [v0.9.2 Neon Auth deployment](DEPLOYMENT_V092.md). Database approval requirements still apply.

# Capsule Hub source audit — v0.6.1

## Basis and scope

Input: the uploaded `cv-creator.zip` (not a remote branch). Original v0.5 app files and v0.6 overlay were both present. The actual frontend package was Next.js and actual backend still used SQLite-only settings and startup migrations. The included shadcn primitives and pnpm lock reflected the original app. The local reference prototype was retained. Reviewed the application tree, configuration, migrations, core API, career models/services/schemas, auth, editor UI, extension and tests. This is a source and regression audit, not a penetration test, visual QA, infrastructure review or executed browser audit.

## Findings and disposition

| Severity | Finding / evidence in supplied source | Disposition in v0.6.1 |
|---|---|---|
| Critical | `payload/` overlay never merged; active Next.js/SQLite/custom auth remained | Consolidated actual source, removed duplicate payload/script |
| Critical | `app/main.py` called `migrate()` at startup | Removed; startup test denies DB access |
| Critical | `app/models.py` unconditionally enabled SQLite connection options and PRAGMA | Integrated dialect-aware engine, pool bounds, TLS check; live PostgreSQL unverified |
| Critical | Local password/JWT auth only, 24h bearer and no refresh/revoke/recovery | Local-only guard; added Clerk public-key session preflight; account mapping/refresh/extension pending |
| High | Regex allowed any Chrome extension origin | Exact configured CORS origins; wildcard denied in Clerk mode |
| High | Legacy users email/password schema; Clerk subject mapping not implemented | Keep legacy local only; proposed approved new schema before provisioning |
| High | `items.payload` text JSON with IDs and duplicated typed compatibility blocks | Deferred to proposed JSONB model; do not migrate production blindly |
| High | Mutable linked resumes, browser print, no independent historical snapshots | Deferred; snapshot/version contract in DB review; cannot reconstruct older submitted contents |
| High | Cross-user service checks exist but physical legacy association constraints do not enforce same owner everywhere | Current checks retained and tested; new composite FK review required |
| High | No concurrent edit protection; collection ID membership checked at write time only | Deferred revision/transaction design and conflict tests |
| High | All career categories loaded in one query function; one mutation refreshed all | Active tab only plus needed lookups; targeted block refresh; browser timing unmeasured |
| High | `entry_data()` did per-entry detail and skill queries for lists | Batch loader; test 15 experience rows = 4 SELECTs including auth |
| Medium | Main page is a large, densely formatted multi-feature component | Preserve visuals; split into feature modules after baseline regression passes |
| Medium | UI exposed full associated skill list by default | Collapsible selector using native details; no theme redesign; visual testing pending |
| Medium | Next and Vite configuration conflict; existing lockfile stale after conversion | Next entry removed, Vite active, stale lock removed; new lockfile generation blocked by registry DNS |
| Medium | Existing cover letter is a simple generated string, not stored document | Implement in Document Studio phase |
| Medium | Extension uses localhost API and direct password login; text parsing and loose label matching | Local development only; replace with verified session and structured mapping before release |
| Medium | List endpoints unpaginated; search stringifies local rows; large IDs lists and payload sizes may become expensive | Pagination, bounded input lengths, proper indexes and load tests in next schema stage |
| Medium | App lacks standardized private-data caching rules, observability, abuse protection and backup restore evidence | Add explicit no-store to billing and session responses; broader privacy/security work pending |
| Medium | Three existing tests were broad and relied on implicit startup migration | Explicit fixture migration, seven additional test cases |
| Low | No backend pricing model | Typed catalog and authenticated free entitlement endpoint; no paid billing or schema changes |

## Performance

Default Experience tab: 12 old category requests versus 2 new category requests, excluding the existing shell requests. The new tab-specific cache uses a 30-second stale window and invalidates on mutations. Main shell still fetches its collections at sign-in; later separate API/cache per view. For 15 experience rows the previous static query pattern was 32 SELECTs (1 auth + 1 entry list + 2 per entry); the new test observes 4. No latency claims are made. Multi-type lists perform one detail query per type plus skill lookup. Pagination still required for large accounts.

## Priorities / release gates

1. Approve physical account and JSONB schema, constraints, ownership and legacy mapping; provision verified Clerk subjects only after that; confirm Google sign-in, session lifecycle and recovery in a real development project. No auto-link by email. No live production DDL.
2. Migrate/verify local and development PostgreSQL data; add import reconciliation, optimistic revision guards, snapshot boundaries, deletion behavior and account export/deletion. Preserve data; don't infer missing history.
3. Split shell and document editor into modules, preserve shadcn visual design, improve keyboard access, mobile editor layout and pagination; test actual React PDF/DOCX render performance, not just UI appearance.
4. Complete extension shared auth and user-reviewed autofill. Add E2E coverage for all core flows, cross-account access, deployment, recovery, secret management, dependency audit, private-data cache rules, rate limits and backup restore.
5. Keep pricing catalog separate from workspace logic; only implement actual subscriptions and payment webhooks after pricing/provider approval and commercial validation. No paid service now.

## What was not verified

Frontend TypeScript transpilation is syntax only. No dependency-resolved typecheck, npm build, browser rendering, Docker build, live Neon or Clerk session, dependency vulnerability scan, concurrency or load benchmark was executed. Package install blocked by DNS in this environment. PostgreSQL migration is explicitly blocked, not claimed ready. No GitHub push or production database access occurred. No current physical JSONB schema was introduced. See `VALIDATION.md` for executed tests.
