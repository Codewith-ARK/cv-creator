> Historical document: any Clerk setup or earlier deployment instructions are superseded by [v0.9.2 Neon Auth deployment](DEPLOYMENT_V092.md). Database approval requirements still apply.

# v0.9 PostgreSQL schema review (NOT approved or applied)

## Why retain the existing tables for this deployment candidate?
The supplied v0.6.1 implements typed Career Vault CRUD, legacy compatibility blocks and capsule/resume references using integer IDs. Replacing its entire physical model with the proposed ten-table UUID schema would combine a high-risk rewrite with new authentication and Vercel hosting. The v0.9 SQL is an **interim compatible option**, not a permanent decision. Review before creating a production database. If you prefer the ten-table consolidation before launch, do not apply this SQL; complete that refactor first. There are no new application tables versus the previous 14-table schema; no billing table, no auth session table, no template table. Existing local accounts are not silently linked or migrated.

| Table | Justification |
|---|---|
| users | Internal integer identity, optional legacy email/password, added external issuer/subject unique pair; Clerk accounts have NULL password and email; no provider secrets. |
| items | Current blocks/capsules/resumes; JSONB payload on PG, existing API contract unchanged. |
| career_entries | Shared entry ID, owner, type, archive and timestamps. |
| career_profiles | Professional identity and contact information distinct from auth. |
| skill_groups | User-owned skill categories. |
| skills | Reusable skill records tied to groups. |
| experiences | Typed employment details; JSONB responsibilities/achievements. |
| educations | Typed education details and JSONB achievements. |
| projects | Typed project details; JSONB responsibilities/achievements. |
| certifications | Typed credentials and expiry details. |
| languages | Typed language/proficiency. |
| profile_links | Links belonging to professional profile. |
| legacy_entry_links | Existing generated compatibility blocks and original legacy text; needed until editor refactor. |
| career_entry_skills | Existing relational associations. |

Existing timestamp and ID conventions are retained. The proposed exact DDL is `backend/schema/001_initial_review.sql`; inspect all columns, indexes, constraints and sequences there. The interim schema retains compatibility duplication, lacks the proposed composite same-owner FKs for all associations, and relies on existing API ownership checks. It does not implement snapshot isolation of previously submitted documents, generalized custom fields, or final template layouts. These remain distinct planned changes. The current UI still uses browser print and source block references. Do not claim this is the final SaaS schema. Use a development branch and test cross-user access before deciding whether to promote it. No DDL has been run on PostgreSQL. SQL is generated offline from SQLAlchemy metadata and wrapped in a transaction; it is for an empty database only, not a migration/upgrade script. No Alembic metadata is created on PostgreSQL. Runtime role setup, restore and schema approval are manual, explicit steps. The only added Alembic revision applies locally to SQLite and leaves existing credentials unchanged.

```mermaid
erDiagram
    users ||--o{ items : owns
    users ||--o{ career_entries : owns
    users ||--o| career_profiles : owns
    users ||--o{ skill_groups : owns
    career_profiles ||--o{ profile_links : owns
    skill_groups ||--o{ skills : contains
    career_entries ||--o| experiences : details
    career_entries ||--o| educations : details
    career_entries ||--o| projects : details
    career_entries ||--o| certifications : details
    career_entries ||--o| languages : details
    career_entries ||--o{ career_entry_skills : references
    skills ||--o{ career_entry_skills : linked
    items ||--o| legacy_entry_links : compatibility
```
