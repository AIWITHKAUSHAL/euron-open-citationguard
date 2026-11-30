# Data model

PostgreSQL 16. The schema is owned by Alembic
(`apps/api/src/citationguard/migrations/versions/`); SQLAlchemy models live in each
domain's `models.py`. Thirteen tables, matching [PLAN.md](../PLAN.md#data-model-postgres-org_id-structural-tenant-scoping).

```mermaid
erDiagram
  organizations ||--o{ memberships : has
  users ||--o{ memberships : belongs_to
  organizations ||--o{ api_keys : issues
  organizations ||--o{ documents : owns
  documents ||--o{ document_versions : has
  organizations ||--o{ verification_runs : owns
  document_versions ||--o{ verification_runs : pinned_by
  verification_runs ||--o{ citations : contains
  citations ||--o{ claims : attributed_to
  claims ||--o{ evidence : supported_by
  claims ||--o{ judge_calls : classified_by
  organizations ||--o{ audit_log : logs
```

## Identity and tenancy

| Table | Purpose | Notable columns |
| --- | --- | --- |
| `organizations` | A tenant | `name`, `slug` unique |
| `users` | A global account (one email, one password); which organizations they belong to is a separate concern | `email` unique, `name`, `password_hash` (argon2), `disabled`, `last_login_at`, `failed_logins`, `locked_until`, `session_version` (bumped on password change or forced sign-out; sessions carrying an older value die) |
| `memberships` | A user's role inside one organization | `(organization_id, user_id)` unique, `role` owner/admin/member/viewer |
| `api_keys` | Organization-scoped credentials for the SDK and CLI | `organization_id`, `prefix` unique, `secret_hash` (peppered), `role` (the role this key acts with), `expires_at`, `revoked_at`, `last_used_at`, `created_by` |

## Documents

| Table | Purpose | Notable columns |
| --- | --- | --- |
| `documents` | A document an organization is tracking | `organization_id`, `name`, `created_by` |
| `document_versions` | Immutable snapshots of a document's text | `document_id`, `version_number`, `raw_text`. A re-upload inserts a new row; no version's `raw_text` is ever updated in place (see [ADR-0003](adr/0003-versioned-reverification-never-overwrites.md)) |

## Verification

| Table | Purpose | Notable columns |
| --- | --- | --- |
| `verification_runs` | One verification pass against exactly one pinned document version | `organization_id`, `document_version_id`, `status` queued/running/completed/failed, `started_at`, `finished_at` |
| `citations` | A citation found while extracting a run | `verification_run_id`, `kind` doi/url/reference_line, `raw_text`, `position` (character offset in the document), `doi`, `url`, `status` valid/invalid/broken, `resolved_title` |
| `claims` | A factual claim attributed to a citation | `citation_id`, `claim_text`, `status` one of the [six states](#the-six-claim-states) |
| `evidence` | A passage retrieved from a citation's resolved source, backing a claim's classification | `claim_id`, `passage`, `source_url` |
| `judge_calls` | The raw request and response for an audited judge classification | `claim_id`, `provider`, `model`, `rubric_version`, `is_same_family_as_document`, `raw_request` (JSONB), `raw_response` (JSONB), `called_at` |

A citation whose claims never needed a judge call (an `invalid_citation` path, see
[ADR-0006](adr/0006-deterministic-first-verification.md)) has zero `judge_calls` rows for
those claims; the absence of a row is itself the proof no model call was made, which the
integration suite asserts directly by querying the count.

## Shared, non-tenant cache

| Table | Purpose | Notable columns |
| --- | --- | --- |
| `source_cache` | A process-wide cache of resolved Crossref metadata, keyed by DOI | `doi` primary key, `title`, `is_retracted`, `retraction_source`, `raw_metadata` (JSONB), `fetched_at` |

`source_cache` has no `organization_id`: DOI metadata is public, published fact, not tenant
data, so it is deliberately shared across every organization (see
[HLD.md](HLD.md#component-responsibilities)).

## Audit (append-only)

| Table | Purpose | Notable columns |
| --- | --- | --- |
| `audit_log` | Every verification run, judge-response reveal, and membership/API key mutation | `at` indexed, `organization_id` nullable (null for events with no organization context, such as sign-in), `actor_id`, `actor_email`, `action`, `target_type`, `target_id`, `details` (JSONB), `ip` |

`audit_log` is append-only by convention and by database trigger: the migration creates a
rule that refuses `UPDATE` and `DELETE` on the table, the same pattern this program's other
projects use for their own append-only ledgers.

## The six claim states

Defined in `citations/models.py`'s `CLAIM_STATUSES` and enforced by the judge's response
vocabulary (`verifiers/judge.py`): `verified`, `partially_supported`, `unsupported`,
`contradicted`, `invalid_citation`, `inconclusive`. See
[ADR-0005](adr/0005-six-state-claim-classification.md) for why each is distinct, and
[verification-methodology.md](verification-methodology.md) for how a verdict reaches one of
them.

## Indexes

Every foreign key used in a list or lookup query has a matching index, created alongside
the table in the initial migration: `api_keys.organization_id`, `memberships.organization_id`
and `memberships.user_id`, `documents.organization_id`, `document_versions.document_id`,
`verification_runs.organization_id` and `verification_runs.document_version_id`,
`citations.verification_run_id`, `claims.citation_id`, `evidence.claim_id`,
`judge_calls.claim_id`, and `audit_log.at` and `audit_log.organization_id`. `users.email`,
`organizations.slug`, `api_keys.prefix` and `source_cache.doi` carry a uniqueness
constraint that also serves as their lookup index.
