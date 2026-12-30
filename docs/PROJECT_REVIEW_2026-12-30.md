# Project review and execution backlog — 30 December 2026

Status: assessment and proposed work order, not authorization for schema changes, deployment, paid services, or optional product expansion.

Stabilization follow-up: the owner selected stabilization as the next milestone. Obsolete tracked source was removed, SQLite resources now close explicitly, current setup guidance was reconciled, and extension availability copy was corrected. The original assessment and initial failing-check evidence below are retained for context; see [VALIDATION.md](VALIDATION.md) for post-fix checks. Docker and hosted integration are separate pending gates.

## Outcome

Capsule Hub has a working local career-data foundation and a partially implemented document workflow. It is currently a v0.9.3 stabilization candidate, not the completed Document Studio described under v0.9 in the historical roadmap. The immediate work is to finish the existing stabilization handoff, get reproducible checks green, and verify managed authentication and persistence in an isolated development environment. Product expansion should follow that baseline.

This review read all 16 existing repository Markdown files (including AGENTS.md and historical guides), application entrypoints, auth, models, career schemas/services/routes, billing, migrations and review SQL, frontend workspace/Vault/field definitions/styles, extension, and build/deployment/test configuration. The reference HTML and old overlay are historical artifacts, not the active application. This is a source review with local checks, not browser QA, a penetration test, or evidence of the live deployment's status.

The checkout started with 19 modified tracked files and several untracked files, including the v0.9.3 guides. Those changes were preserved. This review adds this report and appends current evidence to VALIDATION.md; it does not implement the backlog.

## How the project fits together

| Area | Current implementation | Main files |
|---|---|---|
| Web entry and configuration | React/Vite; explicit hosted Neon mode; local legacy mode restricted to loopback in UI; readable configuration failures | `frontend/src/main.tsx` |
| Identity | Neon SDK Google sign-in/session; API validates signed session JWTs and maps exact branch URL + subject to internal user; local SQLite password auth retained | `frontend/src/features/auth/neon-connection.tsx`, `backend/app/neon_session.py`, `backend/app/auth.py` |
| Workspace | Sidebar, capsules, resume selection/reorder/preview, local login and request wrapper remain in one large component | `frontend/src/app/page.tsx` |
| Career Vault | Typed profile, links, experience, education, projects, certifications, languages, skill groups/skills; search, archive/restore and manual legacy conversion | `frontend/src/features/career/`, `backend/app/modules/career/` |
| Compatibility layer | Structured records generate text blocks; capsules/resumes store ordered block IDs; converted originals are retained | `backend/app/modules/career/service.py`, `backend/app/models.py` |
| Persistence | SQLAlchemy; SQLite for local regression; PostgreSQL JSONB variants; 14-table compatibility bootstrap is review-only | `backend/app/db_config.py`, `backend/schema/001_initial_review.sql` |
| Operations | Native Vercel frontend/backend projects; Docker for local use; liveness/readiness, no-store responses, sanitized logs and request IDs | `backend/index.py`, `backend/app/readiness.py`, `backend/app/diagnostics.py`, `.github/workflows/` |
| Pricing | Server-owned Free/Pro catalog, all users effectively Free, no checkout or locks | `backend/app/modules/billing/` |
| Extension | Manifest V3, localhost API, password login, user-triggered filling of empty inputs from labeled Personal text | `extension/` |

Data flows from typed Vault records into generated compatibility blocks, then into capsules and resumes through block IDs. Updating a source record can therefore change an existing resume. Archiving a career entry intentionally leaves its compatibility block available to existing documents. A resume created from a capsule copies its block ID list; it does not retain an explicit source capsule relationship or independent content snapshot.

## What is present versus unfinished

| Capability | Assessment |
|---|---|
| Typed career CRUD, month dates, ownership checks | Implemented; exercised by local regression tests, with PostgreSQL integration still pending |
| Search, skills, archive/restore, conversion originals | Implemented; search is client-side and list APIs are unpaginated |
| Capsules | Basic title and block membership; summary/overrides, explicit sync, duplication and richer management remain incomplete |
| Resume editor | Single simple live-reference preview; drag reorder plus keyboard buttons; explicit saves; browser Print / Save PDF |
| Document Studio requirements | No immutable versions, revision conflict protection, autosave, independent document drafts, three versioned templates or A4/Letter choice |
| Cover letters | Temporary template string using company/role and first available Experience text; no persisted editable letter document |
| PDF/DOCX | Browser printing exists; reliable multi-page export acceptance is unverified; no DOCX implementation/dependency |
| Answers/custom fields | API supports legacy Answers blocks, but the active Vault has no dedicated answer authoring flow; generalized custom fields are absent |
| Portability/account lifecycle | No structured account JSON import/export, application account deletion or reviewed old-account transfer workflow |
| Extension | Local development only; hosted Neon auth and typed autofill mapping are absent |
| Live auth/deployment | Implementation exists; this review did not verify provider configuration, hosted sign-in, cookie behavior or production schema |

## Executed checks

Environment available here: Windows, Node 24.15.0, Python 3.14.2. The project targets Node 22 and Python 3.12, so these results do not replace checks on the supported runtimes. Docker is not installed/available on PATH.

| Check | Result |
|---|---|
| `corepack pnpm@10.26.0 install --frozen-lockfile` in frontend, with `CI=true` for noninteractive installation | Passed; lockfile accepted and unchanged |
| `corepack pnpm@10.26.0 run typecheck` | Failed: `src/features/auth/clerk-connection.tsx(2,58): error TS2307: Cannot find module '@clerk/react' or its corresponding type declarations.` |
| `corepack pnpm@10.26.0 run build` | Failed at the same TypeScript error; Vite bundling did not run |
| Fresh `backend/.venv`, then `python -m pip install -r requirements.txt httpx` | Passed |
| `python -m unittest discover -s tests -v` under explicit local legacy settings | 23 run, 22 passed, 1 error: `test_adopt_existing_v04` cannot remove open `legacy.db` on Windows (`PermissionError: [WinError 32]`); an additional temporary `test.db` cleanup error appears at interpreter exit |
| `python -m compileall -q app index.py` | Passed |
| `python -m pip check` | Passed |
| Docker, Node 22/Python 3.12, CI, browser, live Vercel/Neon and PostgreSQL tests | Not verified |

The initial unqualified package-manager attempt aborted because an existing modules directory needed noninteractive recreation. The successful run explicitly selected the project's pinned pnpm and `CI=true`; frozen lockfile enforcement remained enabled. No dependency manifest or lockfile was changed. Backend tests used temporary SQLite and mocked provider transport, with no remote database access.

## Prioritized TODOs

### P0 — finish stabilization before adding features

- [x] **S1: Complete obsolete-source cleanup.** Verify the tracked historical copies listed in LOCAL_AGENT_HANDOFF.md, then remove the obsolete Clerk frontend/backend files, Next type declaration, old payload/apply/README-FIRST machinery and duplicate root test. The stale frontend file is a confirmed build blocker even though it is not imported by the running app, because TypeScript includes `src`. Preserve `next-themes`, active Neon auth, the current lockfile and all user changes/data. Do not add Clerk back or exclude broken source to pass checks. Acceptance: actual frozen install, typecheck and standard production build pass.
- [x] **S2: Close SQLite test resources deterministically.** `sqlite3.connect()` context managers commit/rollback but do not close the connection. Review explicit close/closing in `backend/tests/test_migration.py` and `backend/app/migrate.py`, then dispose shared engines/clean the fixture in `backend/tests/test_api.py`. Acceptance: full suite succeeds on Windows without locked-file cleanup failures and on Python 3.12; migration backup and repeat-run preservation assertions remain intact.
- [ ] **S3: Verify supported runtimes and containers (supported-runtime checks passed; Docker pending).** Repeat install/typecheck/build/backend checks on Node 22/Python 3.12; run Docker builds and a local register → Vault → capsule → resume → reload smoke flow when Docker is available. Review the complete pre-existing v0.9.3 diff before committing. Acceptance: no bypasses, no unexpected lockfile drift, no data-volume deletion.
- [x] **S4: Reconcile current documentation.** README still says the lockfile is missing, although it is tracked and passed frozen installation here. Validation still records only the previous environment. Historical banners point to v0.9.2, while v0.9.3 is canonical. The roadmap still names Clerk and uses release labels that do not match delivered capabilities. Acceptance: one clear current entrypoint, preserved historical context, current capability matrix and observed verification results.

### P1 — prove the hosted foundation on development data

- [ ] **H1: Inventory deployment/schema/data before choosing a migration.** Establish the intended development branch, whether any application tables/data already exist, and whether SQLite/Clerk/Neon users need ownership recovery. Prepare a read-only inventory and exact plan; do not apply bootstrap SQL to an existing schema. Depends on decisions D1/D2 below.
- [ ] **H2: Review and test the selected schema with explicit approval.** If the compatibility option is chosen, review all of `001_initial_review.sql`, role grants and owner constraints, then request approval for an exact disposable target before execution. Validate actual PostgreSQL JSONB behavior, constraints, transactions, concurrent first-login provisioning and cross-user associations. Readiness checks table/column presence only; it does not prove constraints, DML permissions or auth.
- [ ] **H3: Verify the existing Neon flow end to end.** Matching Auth/database branches, Google sign-in, refresh, token renewal/expiry, logout, failure/retry states and two-account isolation; create/edit/retrieve data across reload/sign-in cycles. Test Chrome/Edge and Safari/cookie-restricted behavior. Use test accounts and development data. Only consider a domain/proxy adjustment if this demonstrates a need.
- [ ] **H4: Complete release operations.** Confirm Vercel native project roots/defaults, correct public/private variables, restricted runtime DB role, exact CORS/trusted origins, no Data API exposure, no secret/CV logging, request references and tested backup/restore. Record actual CI/deployment evidence separately from local checks. Production deployment/DDL remains a separate approval.
- [x] **H5: Correct extension guidance in the hosted workspace.** The current UI says to load the extension and sign in with the same account, but the shipped extension only supports localhost/password auth. Make the documented and displayed availability accurate while retaining the extension milestone. No new auth architecture is needed for this copy correction.

### P2 — protect documents and complete the core workflow

- [ ] **D1: Design document persistence and concurrency before autosave.** Prepare reviewed schemas/contracts for editable drafts, revision compare-and-set, source provenance, overrides and immutable resolved snapshots with template/layout versions. Specify conflict, explicit sync, duplicate, archive and delete behavior. Schema changes need separate review/approval. Acceptance: Vault edits never silently change a saved/submitted snapshot; conflicting edits cannot overwrite each other silently.
- [ ] **D2: Complete capsule behavior.** Role summaries, selection/reordering, overrides, duplication and explicit Vault synchronization; preserve originals and references during transition. Acceptance: tailoring one capsule cannot mutate another capsule or its Vault sources.
- [ ] **D3: Finish Document Studio in increments.** Persist editable resumes and cover letters; add recoverable autosave after conflict handling, keyboard-accessible ordering, version history, A4/Letter, typography and the three core templates without redesigning the workspace. Acceptance includes draft recovery, explicit snapshots and representative multi-page documents.
- [ ] **D4: Define and implement export acceptance.** PDF output from the selected document version, selectable text, page breaks, long entries, links, fonts and A4/Letter; then DOCX fidelity tests. Evaluate renderer dependencies only with concrete requirements and justify any addition. Current browser printing is not evidence of those acceptance gates.
- [ ] **D5: Close Vault completeness gaps.** Reusable Answers authoring; reviewed typed custom fields; clear no-results/archived states; consistent frontend/server validation and field-level accessible errors. Preserve month precision and never infer missing career details.
- [ ] **D6: Add data portability and account lifecycle.** Versioned JSON export/import with dry-run/validation/reconciliation; safe ownership transfer where required; explicit account deletion coordinating provider/application data, retry behavior and an agreed retention policy. Roundtrip and restore tests must preserve content and relationships.

### P3 — release hardening and extension

- [ ] **R1: Add focused browser integration coverage.** Auth/recovery, Vault conversions, capsule/resume changes, archive/restore, session changes, error states, conflicting saves, document exports and cross-account isolation. No frontend test runner or E2E suite is configured in the current package scripts.
- [ ] **R2: Verify accessibility and responsive behavior.** Keyboard/focus, dialog dismissal/unsaved changes, field errors, drag alternatives, mobile editor, long content and white paper in both themes. Preserve shadcn New York primitives and semantic tokens.
- [ ] **R3: Bound and measure API work.** Pagination and search contracts for unbounded lists, request/string/list limits, relevant indexes after measured queries, and realistic account-size profiling. Keep the existing batch loader and targeted query invalidation; no speculative caching service.
- [ ] **R4: Reduce implementation coupling after regression coverage.** Extract the workspace API/session client, capsule and document features from `page.tsx`; keep the modular monolith and current contracts/visuals. Remove dead UI state as part of targeted changes rather than a redesign.
- [ ] **R5: Finish extension integration.** Reviewed provider session flow, typed field mapping, capsule selection, copy individual answers, minimal permissions and user review before submission. Test on representative forms; no auto-submit or broad host access.
- [ ] **R6: Complete private-beta readiness.** Dependency/security review, appropriate abuse controls, session/recovery policy, privacy/support/deletion procedures, backup restoration and performance evidence. Immediate token revocation is not implemented; document the supported session behavior and review whether it meets the launch policy.

Order: S1–S4 → H1–H4 → document contract/schema review → D2–D6 → release hardening. Browser and accessibility checks should accompany each feature, not wait until the end. Extension delivery may follow the document beta if the release scope explicitly permits that; it remains in core scope.

## Decisions needing the owner's attention

| ID | Decision | Recommendation and tradeoff | Needed when |
|---|---|---|---|
| D1 | Keep the current 14-table compatibility model for initial hosted validation, or complete the proposed 10-table consolidation first? | Keep the current model for isolated auth/persistence validation. Prepare document revisions/snapshots as a separately reviewed change. A full consolidation now combines identity/data migration and editor work; the interim model retains duplication and weaker database ownership constraints. Neither option authorizes DDL. | Before any schema execution/refactor |
| D2 | Is there existing SQLite, Clerk or Neon account data that must remain accessible through the current login? | Inventory and back up first. If data exists, design an explicit proof-of-ownership transfer with reconciliation and rollback. A fresh test account is acceptable only for test data; never merge by email or discard originals. The local checkout alone cannot answer this. | Before account migration or public onboarding |
| D3 | What is the next release's acceptance target: foundation verification, a private document beta, or completion of the full core roadmap? | First close stabilization and hosted verification; then a private document beta centered on independent drafts/snapshots and dependable PDF. State which remaining core items move to later milestones, without presenting them as shipped or dropping them implicitly. | Before committing to a product implementation milestone |
| D4 | What are the actual launch audience, domain/origins and target development environment? | Use a separate development branch and a stable approved preview origin now. Confirm the intended public domains/audience before provider setup and launch; no paid infrastructure change is approved. | Before live integration verification / launch |
| D5 | What retention/recovery policy should account deletion and historical documents follow? | Define explicit permanent-deletion confirmation, provider/app failure handling, backup retention and what recovery is available. Implement only after an agreed policy and reviewed data model. | Before account deletion and external beta onboarding |

Only D1–D3 affect the immediate product path. S1–S4 are already established engineering work and do not need new architecture decisions. D4/D5 can be resolved at their gates. Exact SQL and production deployment still require concrete review/approval under AGENTS.md; this assessment grants neither.

Existing decisions remain settled: React/Vite + FastAPI modular monolith, managed Neon Auth, pnpm with frozen lockfile, current visual language, Free/Pro read-only catalog, and no speculative AI/caching/paid infrastructure. There is no reason from this review to reopen them.

## Documentation map

- Current operating references: `AGENTS.md`, `README.md`, `docs/DEPLOYMENT_V093.md`, `docs/DECISIONS_V093.md`.
- Immediate cleanup instructions and prior evidence: `docs/LOCAL_AGENT_HANDOFF.md`, `docs/VALIDATION.md`.
- Product requirements/proposals: `docs/FEATURE_ROADMAP.md`, `docs/PRICING_MODEL.md`.
- Schema alternatives requiring review: `docs/DATABASE_V09.md`, `docs/DATABASE_REVIEW.md`, plus exact review SQL.
- Historical context: `README-FIRST.md`, `docs/FOUNDATION_SETUP.md`, `docs/SOURCE_AUDIT.md`, `docs/DEPLOYMENT_V09.md`, `docs/DEPLOYMENT_V091.md`, `docs/DEPLOYMENT_V092.md`.

The older deployment/auth directions are historical; schema approval and data-preservation requirements still apply. Release numbers alone should not be used as feature-completion evidence.
