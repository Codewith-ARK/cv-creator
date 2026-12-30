# Capsule Hub v0.9.4 — public product experience

Status: implementation candidate, pending dependency-backed frontend build and browser/hosted acceptance. Baseline: owner-supplied `cv-creator(1).zip` (30 December 2026). The existing lockfile and backend source are preserved exactly. Previous validation records, including the owner's approved one-time schema initialization, are historical evidence, not new actions in this release.

## Approved design decisions

| Decision | Implementation and rationale |
|---|---|
| Neutral with a brand accent | Violet (`#6544dd` icon, scoped HSL brand tokens) distinguishes marketing and account entry; the existing shadcn tokens, dark mode, and white resume paper remain unchanged. Workspace overview uses the accent sparingly. No external font or image service. |
| Animation-heavy landing | Finite staged entry, card motion, state transitions and a playable three-step illustration of the real product. Interactive step selection, explicit Play/Pause, reduced-motion CSS and media query. Motion is opt-in for repeating sequences, not an infinite unsolicited distraction. Illustrations use fictitious sample content and are labeled, not screenshots or data. |
| Split-screen account experience | Shared editorial layout for sign-in/sign-up and connecting/retry states. On narrow screens the decorative panel hides. Existing Neon Google OAuth remains the only hosted sign-in method; local email/password stays loopback-only. |
| Three-step onboarding | Approved for v0.9.5: profile, career foundation, first document; skippable. Not implemented or simulated in this release. |
| Action-oriented workspace | Initial Overview with real existing document records, links to Vault, capsule and resume creation, and loading/error/empty states. No analytics, fake data or new API. |

## Route inventory

| Route | Behavior |
|---|---|
| `/` | Public landing, product demonstration, workflow, CTA |
| `/features` | Current Vault, Capsules, Resume Studio capabilities |
| `/how-it-works` | Interactive Collect / Curate / Create example |
| `/pricing` | Free plan, planned Pro, no checkout or paid claims |
| `/help` | FAQ for current behavior, including live-linked documents and local-only extension |
| `/sign-in` | Branded account entry, Google (hosted) or legacy form (loopback) |
| `/sign-up` | Same provider entry for first-time users, with different copy; Google creates/signs in through Neon |
| `/app` | Protected entry; verify managed session with existing `/auth/me` before mounting workspace |
| Unknown path | Friendly not-found page; SPA host may return HTTP 200 |

## Technical decisions / deviations

- React Router was proposed, but not added here: registry DNS was unavailable and the owner requested reproducible conventional builds. Standard anchor navigation and the existing Vite/Vercel/nginx history fallback cover the small current route surface without a new dependency or hand-written history interception. `app/router.tsx` is a pathname-based document entry switch, **not** a full SPA routing library; public navigation reloads the document. Reassess React Router in the workspace routing refactor, when the dependency can be installed and the lockfile regenerated locally. Workspace subviews remain the existing state-driven UI.
- Public routes are independent of authentication configuration and lazy-load account/workspace code only on account routes. React.lazy/Suspense uses existing React. Missing hosted auth configuration is only shown on account routes; existing strict HTTPS / local-only legacy safeguards are retained. The marketing bundle must not call Neon or the API on public navigation.
- OAuth callback now returns to `/app`, instead of `/`; an authenticated account entry redirects to `/app`, and anonymous workspace entry redirects to `/sign-in`. These paths are fixed same-origin locations, not user-controlled redirect URLs. Test callback with the configured provider and real browser. Sign-out and the existing signed-token account mapping remain unchanged in principle.
- Browser metadata: common static description, OG title/description, favicon and route-specific document title/robots attribute. Dynamic metadata does not guarantee crawler indexing or prevent indexing by non-JS crawlers. SPA fallback does not give a real HTTP 404. Static prerendering, canonical URLs and OG image previews are deferred, as is a public legal policy review. No false claims of complete SEO.
- Public pricing copy is a factual summary of the existing backend catalog, not a new entitlement source. Pro is not available to purchase. Revisit when actual pricing is decided.
- CSS is scoped to marketing/account layouts, native shadcn controls reused. No global token replacement, animation package, image dependency, new env variable or backend API. No changes to career/document storage or data flow; the overview reuses the existing editor dialogs.
- The existing auth SDK token acquisition, account provisioning, diagnostics and backend authorization are retained. Production email/password sign-in, signup, verification and recovery are explicitly pending. No fake/inactive credential fields on hosted pages. Real OAuth/browser compatibility remains unverified.
- Secrets and generated caches are excluded from the shared ZIP: all actual .env/.env.local, .neon link, pyc/caches, local databases, node_modules, .venv, dist, etc. Keep your private local copies in place on update. No production database calls, DDL, external provider changes, or Git push in this release.

## Structure

- `app/router.tsx`: entry route selection and lazy loading.
- `layouts/marketing-layout.tsx`, `layouts/auth-layout.tsx`: separate public and account shells.
- `pages/marketing/pages.tsx`, `product-demo.tsx`: actual public pages and illustrative demo.
- `components/shared/brand.tsx`, `app/marketing.css`, `public/capsule.svg`: accent, responsive design and motion.
- `features/auth/account-entry.tsx`, `neon-connection.tsx`: existing configuration validation and auth flow with new entry routes.
- `features/workspace/overview.tsx`: actionable initial view, integrated minimally into `app/page.tsx`.

## Release acceptance and handoff

Read `AGENTS.md` and `docs/DEPLOYMENT_V093.md` first. No new Vercel environment variables or settings required. Existing SPA rewrite and nginx fallback remain unchanged. Keep the included lockfile. In your local checkout, preserve private env files, project link and database, merge the new source, then run the usual commands (not production migration):

```sh
cd frontend
corepack pnpm@10.26.0 install --frozen-lockfile
corepack pnpm@10.26.0 run typecheck
corepack pnpm@10.26.0 run build
corepack pnpm@10.26.0 run dev
```

Use the known-good local backend environment separately; Python 3.12, temporary SQLite test DBs and development/legacy mode for regression tests. Do not load production DATABASE_URL in the test shell.

Browser acceptance (pending): public routes and reload on direct URL; missing auth config does not block public site; nav/CTA and fallback page; interactive demo buttons and pause/reduced-motion; keyboard focus and 320/768/1440px layouts; both themes; local account signup/sign-in; Google sign-in/signup and callback /app on development Neon branch; existing session on /sign-in; anonymous /app; retry on API failure; signed-in overview with empty and populated data; create/open existing documents, logout, browser refresh. Check no private data rendered on public routes, no unexpected requests there, no JS console errors. Verify actual Vercel deep links, /health, /ready and /auth/me, plus data persistence and two-account isolation before public use.

## Release sequence (approved experience, proposed implementation boundaries)

| Release | Scope / acceptance |
|---|---|
| v0.9.4 | Public site, navigation, branded Google account entry and overview; build/browser/deployment verification still pending |
| v0.9.5 | Managed email/password, verification and recovery, account settings and skippable three-step onboarding; provider capabilities and end-to-end auth tests |
| v0.9.6 | Workspace routes/refactor, Career Vault, role capsules, reusable answers and custom fields; review data model before any schema change |
| v0.9.7 | Document Studio, immutable snapshots, autosave, templates, PDF/DOCX exports; explicit schema review first |
| v1.0 | Accessibility, portability, extension integration, security, privacy/terms, performance and verified public beta |

No additional dependencies or schema changes until justified and approved.
