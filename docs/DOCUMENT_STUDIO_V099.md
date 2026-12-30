# Capsule Hub v0.9.9 — Document Studio refinement

## Baseline and scope

The delivered v0.9.8 archive is the baseline. The screenshots show disjoint editing controls, a raw generated profile rendered as a resume header, and a narrow cover-letter layout when developer tools reduce the available width. No later local source or live deployment state was supplied. Reconcile local fixes before replacing source. No database migration, environment variable, deployment configuration, pricing or authentication changes. Preserve `.git`, private environment files and database volumes.

## Implemented

- Shared `StudioFrame` and `EditorCard` for resumes and cover letters. A single action bar contains save state, manual save, export dropdown and destructive/duplicate actions. Existing autosave, revisions and confirmation behavior are preserved.
- Width-aware CSS container query: two panels at an editor width of at least 800 CSS pixels; Edit/Preview controls at narrower widths. The canvas uses an A4-proportioned white sheet, responsive type/padding, and category hierarchy. This is a continuous preview; actual pagination is handled by browser print. Print switches to normal flow and reveals the preview even in mobile Edit mode. Verify multi-page output in an actual build.
- Generated personal profile display removes the redundant Name/First name/Last name prefix only when its exact generated form matches the block title. Known contact values are grouped. All stored content remains unchanged; manual blocks that do not match retain their text. Adjacent records are grouped by category without reordering. Copy text and DOCX apply equivalent presentation; DOCX uses Word styles and is not a pixel-identical print replica.
- Roboto replaces Inter across body/controls/navigation and Tailwind's sans family. Space Grotesk remains the display font, including headings. Google Fonts stylesheet uses display=swap; fallback is Segoe UI/system sans. Network font loading and layout shift need live checks. Resume/letter template fonts remain separate from UI. No font files included. Existing global spacing, radius and neutral/violet color tokens remain intact.
- A single shadcn-style Sonner wrapper follows next-themes and semantic HSL tokens. Explicit save/create/delete/duplicate, career record mutations, copy/download and CV import provide feedback. Routine successful autosaves only update inline status; failures show a toast and preserve inline error details. No universal GET-request toasts, no personal data in toast strings. Existing auth feedback stays inline.
- Source audit finds no raw input/select/textarea/button outside the shared UI primitive directory. File upload uses the existing shadcn Input. Semantic layout elements and accessible Radix primitives are intentional.

## CV import — deliberately lightweight

In Resume Studio choose Import CV, upload a text-based PDF, DOCX or UTF-8 TXT (or paste text), then review suggested sections. Recognized standalone English headings are mapped to existing categories. Edit title, category and text, remove or add sections before confirming. Rename the introduction to your name if appropriate. The import does not infer job dates, employers, names, contact fields, skills or qualifications, does not OCR images, does not use AI, does not reproduce an uploaded layout and does not overwrite structured profile fields. Complex PDF reading order and DOCX tables may need correction; headers, text boxes, nested objects, images and scanned documents are not guaranteed. Use paste/manual editing if parsing fails.

API:
- `POST /api/v1/documents/import/preview?format=pdf|docx|txt`: authenticated raw binary body; returns `{sections: [{title,category,content}]}` with no writes. Raw request streaming avoids adding multipart dependency and is supported by the existing CORS configuration. Only the application's backend receives the file; no external parser or object storage. Uploaded bytes are held in memory and discarded when the request completes. No intentional logging of source content or filename.
- `POST /api/v1/documents/import/commit`: authenticated JSON `{title, sections}`. Explicit confirmation creates new freeform Vault blocks and a Modern-template resume snapshot in one SQLAlchemy transaction. All records are scoped to the current verified account. Existing data is never overwritten. Duplicate imports create separate records, not automatic deduplication. Imported sections can be converted or edited in the existing Vault. This is not structured CV ingestion.
- Limits: 2 MiB uploaded bytes, 12 PDF pages, 15,000 extracted/reviewed characters, 20 sections, 200-character titles. DOCX ZIP checks at most 500 members and 16 MiB total declared uncompressed size, no encrypted archive; PDF encrypted/invalid/no-text files rejected. These are application/resource bounds, not complete sandboxing. Before opening to untrusted public users, verify patched parser dependency, adversarial compressed PDF resource use, request throttling and runtime time/memory limits. No claim of robust malicious-file isolation.

## Dependency and deployment decisions

| Change | Why / verification |
|---|---|
| `sonner==2.0.7` in package.json (npm exact specifier `2.0.7`) | User-requested shadcn Sonner. Reuses next-themes and existing React; no additional state library. |
| pnpm-lock.yaml Sonner importer, package and snapshot | Registry DNS failed; manually added the minimal no-transitive-dependency entry using identical integrity and peer ranges from independently published pnpm locks (https://github.com/Monkestation/game-hub/blob/main/pnpm-lock.yaml and https://github.com/itsyasirkhandev/vinext/blob/main/pnpm-lock.yaml). Existing resolved peers retained. Static manifest equality verified, but package integrity/frozen installation not executed. If the install fails, regenerate with pnpm lockfile-only, review the diff and rerun frozen install. Do not disable frozen checks. |
| `pypdf==7.4.2` in requirements.txt and pyproject.toml | Pure-Python PDF text extraction; current release listed at https://pypi.org/project/pypdf/7.4.2/. Runtime APIs exercised with locally available 5.9.0 only; pinned version still requires installation and regression verification. |
| Existing `python-docx` | Reused for DOCX extraction and export. No new Word parser. |
| CSS container queries | Conventional modern-browser solution to sidebar/devtools width changes, no resize observer/animation dependency. Mobile controls use existing shadcn buttons. |

Deploy backend first to make import endpoints available. Frontend depends on Sonner; run frozen installation and actual build locally before pushing. No new credentials or Neon DDL. Existing Vercel projects and routes remain.

## Local agent acceptance checklist

1. Reconcile all local changes after v0.9.8. Run `corepack pnpm@10.26.0 install --frozen-lockfile`, `corepack pnpm@10.26.0 run typecheck`, `corepack pnpm@10.26.0 run build` in frontend. If lock fails, run `corepack pnpm@10.26.0 install --lockfile-only`, inspect changes, then frozen install again. Never discard the lockfile, bypass checking or restore Clerk. Inspect exact Sonner declarations; keep the wrapper conventional.
2. Install backend requirements into Python 3.12 virtualenv, run `python -m unittest discover -s tests -v` from backend (httpx required). Ensure phone tests are no longer skipped and test pinned pypdf. No production credentials during tests.
3. Test actual browser rendering at available editor widths 480, 800, 1000 and 1200 px, with sidebar expanded/collapsed and devtools open. Test light/dark, Roboto and fallback, mobile Edit/Preview, long section titles, keyboard reorder, modal focus, export menu, stable save feedback and no toast spam. Verify actual PDF printing including multi-page overflow and absence of sidebar/toolbar/toasts; compare DOCX and copy text for content consistency.
4. Use disposable development accounts: valid PDF/DOCX/TXT, scanned/empty/malformed/encrypted/oversize files, paste, edit/remove suggestions, cancel with no writes, failed commit rollback, confirmed import and ownership. Confirm existing snapshots, autosave conflicts, duplication, cover letters, exports, existing authentication and onboarding remain intact.
5. Deploy backend then frontend. Verify `/health`, `/ready`, authenticated import/exports, and normal CRUD. Review Vercel runtime logs. Document actual results; no v1.0 public launch until security/portability/account deletion/extension/legal and real integration gates are addressed.
