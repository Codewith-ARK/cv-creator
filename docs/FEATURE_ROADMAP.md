# v1.2 product direction (supersedes earlier sequencing)

- v1.2: unified Career Vault, cached category counts, compact record rows, preview drawer and selection-to-capsule/résumé. This bundle.
- Next: validate Companion on permitted real application forms and confirm live hosted sign-in.
- Proposed next product milestone: dedicated CV assembly workflow and experience-letter draft authoring, after reviewing the experience-letter data/authority contract.
- Later: granular reusable achievements, explicit source updates, document history, better structured CV import, application tracker. No billing work yet.

Details: [ATOMIC_VAULT_V12.md](ATOMIC_VAULT_V12.md).

## v0.9.8 — UI polish

Source candidate: profile validation and country/city/phone search, shared shadcn controls, fonts, semantic colors, motion and layout stability. Local QA gate remains before v1.0. See UI_POLISH_V098.md.

## v0.9.5 status

Account lifecycle and three-step onboarding source candidate delivered; pending full SDK-backed typecheck/build and live provider/browser checks. See [account experience](ACCOUNT_EXPERIENCE_V095.md). Next: v0.9.6 Career Vault and workspace refinement after verification. Document Studio persistence remains a separately reviewed milestone.

> Current release sequence: [v0.9.4 product experience plan](PRODUCT_EXPERIENCE_V094.md#release-sequence-approved-experience-proposed-implementation-boundaries). Historical implementation groups below are preserved for context.

> Historical document: any Clerk setup or earlier deployment instructions are superseded by [v0.9.3 deployment guide](DEPLOYMENT_V093.md). Database approval requirements still apply.

# Capsule Hub — feature roadmap

Status: reference and prioritization document, not authorization to implement. Scope is frozen to core product until explicitly expanded. Release labels are proposals, not deadlines. All optional ideas require a separate review. The current baseline is cv-creator main at 4de9e26d078d7a9f982fa7c2a7b101202e8b46b0.

## Product model

Current status (30 December 2026): stabilization and hosted verification are the next milestone. Managed Neon Auth is the active provider. Typed Career Vault CRUD, basic capsules and a live-reference resume preview exist; the Document Studio, snapshots, conflict protection, DOCX and portability described below remain incomplete. Historical release labels are planning groups, not evidence that those features shipped. See [current project review](PROJECT_REVIEW_2026-12-30.md) and [validation](VALIDATION.md).

Enter professional data once; reuse, tailor, and export it without silently changing past documents.

```mermaid
flowchart TD
    V[Career Vault: authoritative structured blocks] --> C[Role Capsules: selection and overrides]
    C --> D[Document Studio: editable drafts]
    D --> S[Explicit immutable snapshots]
    S --> P[PDF and DOCX export]
    C --> E[Browser extension: user-controlled autofill]
    C -. later .-> W[Public portfolio]
    S -. later .-> J[Application tracker]
```

## Approved core scope, grouped releases

| Release | Cohesive feature bundle | Acceptance gate |
|---|---|---|
| v0.6 | Vite conversion, existing UI preservation, Neon read-only connectivity, Clerk session preflight, explicit migration policy | Local legacy workflow and build; Clerk verification and SELECT 1 independently tested |
| v0.7 | Approved physical schema, managed account mapping, Google sign-in, persistent sessions, account settings, local-data migration | Verified isolation, identity mapping and safe migration in disposable database |
| v0.8 | Career Vault and role capsules: typed blocks, custom fields, skill groups, search/archive, ordering, summaries and overrides | Create/edit/reuse data without loss or unwanted mutation |
| v0.9 | Document Studio: resume and cover letter drafts, drag-and-drop, live preview, A4/Letter, typography, 3 resume templates, autosave, duplication and snapshots | Edit and export representative multi-page documents reliably |
| v0.10 | PDF/DOCX export, JSON import/export, data portability, guided onboarding and account deletion | Roundtrip data and export tests; safe deletion and user recovery |
| v0.11 | Extension authentication, role selection, autofill/copy answers, user review before submission | Chrome extension integration tests; no broad host permissions or automatic submission |
| v1.0 | Accessibility, responsive layout, security and performance tests, deployable containers, restore drill, privacy and private beta | Full release checklist and explicit production migration/deployment approval |

Account verification and recovery should use managed Neon Auth's configured sign-in methods, not a duplicate password system. Google sign-in is the primary entry; email fallback/recovery and device/session management require provider verification before being promised. Existing account linking requires verified control of both identities; never infer it from matching email alone. Clerk references in historical release rows describe superseded implementation stages.

### Core requirements by area

- **Account:** Google sign-in, verification/recovery where applicable, persistent sessions, onboarding, profile/settings, data export and deletion.
- **Vault:** personal details, experience, education, skills, projects, certificates, languages, custom blocks, reusable application answers, search and filters, archive/restore, structured JSON import/export.
- **Capsules:** create/duplicate/manage, select and reorder, role summaries and overrides, preview, explicit synchronization with the Vault.
- **Documents:** resumes and cover letters, keyboard-accessible reorder, live preview, autosave and conflict protection, three templates, PDF/DOCX, duplication, version history, page setup.
- **Extension:** same provider identity, capsule selector, typed autofill, copy individual fields, review before submission.

## Later ideas — not in the approved implementation scope

| Area | Candidate features |
|---|---|
| Career intelligence | PDF/DOCX resume import; job description matching; skill-gap analysis; achievement journal; interview preparation; certification expiry reminders; career progression timeline; career path recommendations |
| Applications | Job tracker; saved job descriptions; attach submitted document versions; follow-up reminders; application analytics; capture listings via extension; ATS-specific autofill |
| Documents | Academic CVs; public resume sharing; generated portfolio; professional biography; motivation and recommendation letters; freelance proposals; multilingual resumes; custom template designer |
| AI (opt-in only) | Resume bullet rewriting; job-specific tailoring; personalized cover letters; structured resume extraction; interview questions; evidence-based skill matching; data-completeness suggestions; bring-your-own API key |
| Commercial | Subscription and entitlements; premium templates; template marketplace; career-coach collaboration; university career services; white-label workspaces; organization accounts; developer API and integrations |

Prioritize resume import (onboarding), application tracker (complete workflow), achievement journal (retention), reusable answers (already core), and data export (already core). Do not implement optional features until product evidence or a user decision supports them. AI must not silently write Vault data or invent credentials. Public sharing needs explicit publication and revocation. Billing is deferred while spending is frozen.

## Design rules

Keep the existing New York shadcn design and semantic tokens, light/dark themes and white resume paper. Do not build a metrics dashboard. Keep generous editor space, concise navigation, accessible labels and keyboard equivalents. Show primary actions directly; tuck secondary actions into accessible menus, drawers, or popovers. Avoid needless badges and decorative visual elements. Keep editing responsive and avoid re-rendering entire PDFs on each keystroke. Use local draft state with debounced save, explicit errors and conflict protection. Use targeted query invalidation instead of global refetches.

## Scaling and operational roadmap

```mermaid
flowchart LR
    Web[React Vite] --> API[FastAPI modular monolith]
    Ext[Chrome extension] --> API
    Web --> Auth[Neon Auth]
    Ext --> Auth
    Auth -. signed session .-> API
    API --> DB[Neon PostgreSQL]
    API -. measured need .-> Jobs[Export/import workers]
    API -. measured need .-> Store[Object storage]
```

Cache immutable static assets at CDN; use TanStack Query for private client data; keep private responses out of shared caches. Optimize measured SQL, connections and payload size first. Add workers for proven long-running work, targeted caching only for measured repeated expensive reads, replicas only for sustained read saturation, and microservices only for independent scaling or isolation needs. No Redis, queues, Kubernetes or paid services at the start. Use local Docker first, with budget and terms review before any public hosting.

## Release checklist

- [ ] Real frontend production build, backend tests and container smoke tests pass.
- [ ] PostgreSQL integration tested on an isolated database; migrations reviewed and approved.
- [ ] Authentication, expired sessions, account recovery, logout, cross-user ownership and extension permissions verified.
- [ ] Autosave/conflict resolution, version snapshots, exports, import and data deletion verified.
- [ ] Responsive and keyboard UX, performance profiling, backup restoration, secrets, privacy and spending reviewed.

## Product guardrails

Treat private career information as sensitive. No credentials in frontend bundles or Git. No automatic PostgreSQL migrations. No production schema changes or deployments without explicit approval. No paid plan, billing-enabled service or new external dependency without review. Preserve legacy data until migration reconciliation and backup verification are complete.

## v0.6.1 implementation status

The full source bundle now incorporates v0.6 foundation files and introduces a backend Free/Pro catalog with no pricing decisions, restrictions or checkout beyond the zero-cost free plan. This does not change the core scope or authorize optional future features. Account mapping and approved JSONB migration remain the next gate. Future features remain ideas, not implementation commitments.

## Current release sequence (v0.9.7)

v0.9.6 and v0.9.7 are combined into one candidate. See WORKSPACE_DOCUMENTS_V097.md for actual scope. Validate v0.9.5 auth and onboarding plus the combined editor release before public beta. Full structured custom fields, durable version history, optimized document list fetching, account deletion, data portability, hosted browser extension and legal/security/QA gates remain pending. Do not introduce schema changes before review.

## v0.9.9 — Document polish and review-first CV import

Shared resume/letter editor, Sonner, Roboto and lightweight PDF/DOCX/TXT extraction + reviewed freeform import. Full structured parsing, OCR, version history, account portability/deletion, hosted extension and beta readiness remain pending. No physical schema changes. See DOCUMENT_STUDIO_V099.md.

## Current release sequencing

- v1.0: freeze v0.9.9 core baseline; verify exact build and production behavior before release tag.
- v1.1: Companion, SaaS account/support pages and progressive-disclosure UI candidate. See RELEASE_V11.md.
- Next: real browser/hosted QA, authorized ATS compatibility and small colleague pilot. No new features until these pass.
- Later: application tracker, structured document/Vault maturity, optional AI and monetization. Billing/subscriptions explicitly deferred.
