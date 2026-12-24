> Historical document: any Clerk setup or earlier deployment instructions are superseded by [v0.9.2 Neon Auth deployment](DEPLOYMENT_V092.md). Database approval requirements still apply.

# Database review — proposed, not executable

The v0.6 release intentionally does not create or alter PostgreSQL application tables. The existing SQLite schema has 14 application tables and duplicate generated compatibility records. The following is the proposed physical direction for the next release, subject to column-level review. Do not run the old SQLite Alembic revisions against Neon.

## Candidate entities (10 tables)

| Table | Proposed columns / key constraints | Reason |
|---|---|---|
| users | UUID id PK; external_subject UNIQUE NOT NULL; created_at, updated_at timestamptz | Stable app identity, Clerk subject, no passwords |
| career_profiles | user_id PK/FK users; profile JSONB validated; schema_version; revision; timestamps | Professional identity distinct from login |
| blocks | UUID id PK; user_id FK; type; title; content JSONB; schema_version; revision; archived_at; timestamps; UNIQUE(user_id,id) | Typed reusable career data and custom fields |
| skill_groups | UUID id PK; user_id FK; name; timestamps; UNIQUE(user_id,name); UNIQUE(user_id,id) | User-defined grouping |
| skills | UUID id PK; user_id; group_id; name; proficiency; metadata JSONB; timestamps; UNIQUE(user_id,id); FK(user_id,group_id) | Reusable skill identities |
| block_skills | user_id, block_id, skill_id composite references; PK(block_id,skill_id) | Relational many-to-many with same-owner constraints |
| capsules | UUID id PK; user_id FK; title; summary; settings JSONB; revision; timestamps; UNIQUE(user_id,id) | Role-specific presentation |
| capsule_blocks | user_id; capsule_id; block_id; position; overrides JSONB; PK(capsule_id,block_id); same-owner FKs; unique order constraint | Ordered membership and overrides |
| documents | UUID id PK; user_id FK; source_capsule_id nullable; kind; title; draft JSONB; layout JSONB; template_key; template_version; revision; timestamps; UNIQUE(user_id,id) | Editable state, optimistic concurrency |
| document_versions | UUID id PK; user_id; document_id; version_no; snapshot JSONB; created_at; unique(document_id,version_no); same-owner FK | Immutable content/layout snapshots; independent of later Vault changes |

No extra template, organization, billing or analytics tables initially. Templates are versioned application definitions. Skill grouping and associations may be consolidated only after assessing current records and queries. UUID vs integer migration mapping, ordering/reorder transaction strategy, field bounds, deletion policy, index choices and exact DDL are still pending review. JSONB object checks, Pydantic discriminated schemas, and schema versions are mandatory. A custom field needs a stable key, label, declared type, and validated value, not arbitrary executable markup. Only promote frequently queried fields to columns or indexes based on evidence. Template and document settings are validated allowlists; do not store arbitrary CSS/HTML or remote URLs to execute.

```mermaid
erDiagram
    USERS ||--o| CAREER_PROFILES : owns
    USERS ||--o{ BLOCKS : owns
    USERS ||--o{ SKILL_GROUPS : owns
    SKILL_GROUPS ||--o{ SKILLS : contains
    BLOCKS ||--o{ BLOCK_SKILLS : references
    SKILLS ||--o{ BLOCK_SKILLS : referenced
    USERS ||--o{ CAPSULES : owns
    CAPSULES ||--o{ CAPSULE_BLOCKS : contains
    BLOCKS ||--o{ CAPSULE_BLOCKS : selected
    USERS ||--o{ DOCUMENTS : owns
    CAPSULES o|--o{ DOCUMENTS : source
    DOCUMENTS ||--o{ DOCUMENT_VERSIONS : snapshots
```

## Ownership and documents

Every authenticated route resolves a verified Clerk subject to an internal user. Scope reads/writes by that internal id; never trust user_id from a request. Cross-owner associations must be rejected in services and constrained in Postgres using composite FKs. Use a version/revision for compare-and-set writes. Explicit sync pulls the latest source into drafts while preserving overrides. An exported/submitted snapshot includes resolved content and exact layout/template version, not just mutable source ids. Account deletion must reconcile identity provider and app data with explicit recovery/retry procedures. No automatic linking by email; existing local accounts must prove ownership before linking. No password hashes copied into the new system.

## Legacy conversion plan

1. Inventory existing SQLite accounts and rows; copy a backup, verify integrity, preserve original source IDs in a migration mapping file (protect personal data).
2. Transform existing typed detail tables and `items` into canonical blocks. Keep original unconverted records in a reviewable export; never guess missing dates. Map profile, skills and links explicitly.
3. Map capsule/resume block IDs and positions to new UUIDs. Snapshot the currently resolvable contents; older submitted versions cannot be reconstructed if not retained.
4. Run a dry-run on disposable Postgres, reconcile counts and relationship mappings, record exceptions. Do not drop legacy data.
5. Review exact migration SQL, test backup restore, use direct migration credentials and separate limited runtime credentials. Apply only with explicit user approval.

## Current integration boundary

`DATABASE_URL` is runtime pooled URL, never a migration credential. The foundation supports read-only SELECT 1 and blocks PostgreSQL Alembic execution. Clerk verification proves the provider session but intentionally does not provision accounts or unlock workspace data. Next release needs explicit approval of the physical schema and legacy account mapping. No production credentials are required to review this document.

## v0.6.1 clarification

The pricing catalog now exists in code (`app/modules/billing/plans.py`), with Free available and Pro planned. No billing table or new migration is introduced. A future subscription table requires a separate approval. The account/JSONB physical schema above remains proposed; v0.6.1 does not create it. The current consolidated source retains the existing typed SQLite models for local regression.

## v0.9 update
The exact 14-table compatibility bootstrap is now in `backend/schema/001_initial_review.sql`, with justification in `docs/DATABASE_V09.md`. It is an alternative interim schema, not approval of the ten-table proposal above. No PostgreSQL migration has been executed. Use the v0.9 deployment guide instead of the old setup instructions. Clerk account provisioning is implemented for PostgreSQL only.
