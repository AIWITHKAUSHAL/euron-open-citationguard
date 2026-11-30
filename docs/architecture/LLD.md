# Low-Level Design

Module-level detail behind the [HLD](HLD.md). Code paths reference real files; nothing
here is aspirational.

- [Code layout](#code-layout)
- [The verification pipeline, step by step](#the-verification-pipeline-step-by-step)
- [Citation extraction](#citation-extraction)
- [Source resolution](#source-resolution)
- [Claim classification](#claim-classification)
- [Tenant isolation](#tenant-isolation)
- [The admin API surface](#the-admin-api-surface)
- [The Python SDK and CLI](#the-python-sdk-and-cli)

## Code layout

`apps/api/src/citationguard/` is one package by domain, each with the same shape
(`router.py`, `schemas.py`, `service.py`, `repository.py`, `models.py`):

```
core/            config.py (Settings, guard()), db.py, redis.py, errors.py, logging.py, deps.py
auth/            session cookies, password hashing, login/logout
users/           user accounts (global identity)
orgs/            organizations, memberships, roles (owner/admin/member/viewer)
api_keys/        organization-scoped API keys for the SDK and CLI
documents/       Document, DocumentVersion (upload, versioning)
citations/       Citation, Claim, Evidence, JudgeCall models; extraction + resolution
claims/          claim extraction, evidence retrieval, six-state classification orchestration
sources/         the Crossref client, SourceCache, retraction parsing
verifiers/       the judge Protocol, the rubric, same-family detection (schema.py, judge.py, providers.py)
runs/            VerificationRun orchestration, the worker's claim loop
reports/         JSON/CSV export of a completed run
audit/           append-only AuditLog
system/          /healthz, /readyz, /metrics
main.py          app factory: create_app() wires routers, middleware, lifespan
worker.py        citationguard worker: claims queued runs, drives the pipeline
cli.py           citationguard serve|worker|migrate|revision|seed-demo|create-owner|openapi
```

`apps/api/src/mocksource/` and `apps/api/src/mockai/` are separate small packages (not
`citationguard` domains) so they can be excluded from a production image build without
touching application code; `MOCK_SOURCE_URL`/`MOCK_AI_URL` is the only thing that selects
them. `sdk/python/src/citationguard_sdk` and `sdk/python/src/citationguard_cli` import
nothing from `apps/api`; they talk to the admin API over HTTP like any other client.

## The verification pipeline, step by step

1. **Upload.** `POST /api/v1/documents` (or a first upload with a name) creates a
   `Document`; the raw text becomes a `DocumentVersion` with `version_number = 1`.
   Re-uploading against the same document id increments `version_number`; the previous
   version's `raw_text` is never modified (see
   [ADR-0003](adr/0003-versioned-reverification-never-overwrites.md)).
2. **Queue.** `POST /api/v1/runs {document_version_id}` inserts a `VerificationRun` with
   `status = "queued"`.
3. **Claim.** The worker polls for queued runs with `SELECT ... FOR UPDATE SKIP LOCKED`
   and transitions the claimed row to `status = "running"`, `started_at = now()`. Multiple
   worker replicas never claim the same row.
4. **Extract citations.** `citations.service` scans the document text for three citation
   shapes: a DOI pattern (`10.\d{4,9}/\S+`), a bare URL, and a simple structured
   reference-list line. Each match becomes a `Citation` row with `kind`, `raw_text` and its
   character `position` in the document, `status` initially unset.
5. **Resolve each citation.**
   - A DOI citation calls `sources.client` against `settings.source_base_url()` (the real
     Crossref API, or `MOCK_SOURCE_URL` for local/CI/demo). A successful response's title,
     author and year are compared against what the citation text claims; a mismatch is
     recorded but does not by itself invalidate the citation. `update-type: retraction` in
     the response sets `is_retracted = true` without changing `status` away from `valid`
     (retraction and invalidity are different findings, see
     [ADR-0005](adr/0005-six-state-claim-classification.md)). A non-resolving DOI sets
     `status = "invalid"`.
   - A URL citation issues an HTTP HEAD (falling back to GET on a HEAD failure) against
     the literal URL; a non-2xx final response (after redirects) sets `status = "broken"`.
   - Every resolution, successful or not, upserts `source_cache` by DOI so a second
     organization's citation to the same DOI within the TTL skips the network call.
6. **Extract claims.** For each citation whose `status` is `valid` (including a retracted
   one, since the claim-evidence question is independent of retraction), `claims.service`
   extracts the nearby factual claim text into one `Claim` row per citation. A citation
   whose `status` is `invalid` or `broken` gets claims created directly with
   `status = "invalid_citation"` and no evidence retrieval, no judge call
   ([ADR-0006](adr/0006-deterministic-first-verification.md)).
7. **Retrieve evidence.** For a claim that still needs classification, the resolved
   source's abstract (and further available metadata) becomes one `Evidence` row linked to
   the claim, with the `source_url` it came from.
8. **Classify.** `verifiers.judge.classify_claim` renders the rubric prompt
   (`_rubric_prompt`) with the claim text and evidence passage, calls the configured judge
   (`settings.judge_base_url(provider)`, or `MOCK_AI_URL`), parses exactly one JSON object
   out of the response (`_parse_judge_response`, tolerant of surrounding prose, strict
   about an unparseable or out-of-vocabulary status), and returns a `ClassificationResult`
   carrying `status`, `reasoning`, `rubric_version`, `judge_model`, `judge_provider` and
   `same_family_warning`. A `JudgeCall` row stores the raw request and response verbatim.
9. **Complete.** Once every citation's claims are resolved, the run's `status` becomes
   `"completed"`, `finished_at = now()`. Any unexpected exception during steps 4 to 8 marks
   the run `"failed"` without losing the citations and claims already written for earlier
   citations in the same document (each citation's resolution is its own transaction).

## Citation extraction

Three regex-driven extractors live in `citations/service.py`, run in a fixed order so a
reference-list line is not double-counted as a bare URL:

1. DOI pattern (the citation's `kind = "doi"`, `doi` populated).
2. Bare URL not already captured as part of a DOI match (`kind = "url"`, `url` populated).
3. A structured reference-list line (`kind = "reference_line"`) for text that names an
   author, year and title without a resolvable identifier; these are flagged for context
   but cannot be deterministically resolved, matching the brief's own scoping (a dedicated
   citation-style parser is roadmap, not 0.1.0, see [PLAN.md](../PLAN.md#roadmap-not-010)).

## Source resolution

`sources/client.py` wraps `httpx.AsyncClient` against `settings.source_base_url()`, sending
`settings.source_contact_email` in the request per Crossref's polite-pool convention. The
mock service (`apps/api/src/mocksource`) speaks the same response shape, including a
deliberately non-resolving test DOI and a deliberately retracted test DOI, so the demo seed
and the integration suite exercise every branch of step 5 above with zero real network
access. Swapping `MOCK_SOURCE_URL` for an empty value is the only code change needed to
point at the real Crossref API; no call site branches on which one is active.

## Claim classification

`verifiers/schema.py` defines the typed boundary between the claims domain and the judge:
`ClaimCase` (what goes in: claim text, evidence passage), `ClassificationResult` (what
comes out), and `ProviderFamily` (a `Literal` covering the provider identifiers the
same-family comparison in `judge.py` understands, plus `"mock"`, which is never treated as
a same-family match regardless of what it is compared against). `verifiers/providers.py`
holds the two live `JudgeProvider` implementations (OpenAI-compatible, Anthropic Messages
API) behind the `JudgeProvider` Protocol `judge.py` depends on; `verifiers/mock_judge.py` is
a third implementation with deterministic, keyword-driven responses for tests, CI and the
demo. Adding a new judge provider means adding one file that implements `complete`, not
editing a dispatch table in several places (the same "interfaces at the edges" convention
this program's other projects follow for external systems).

## Tenant isolation

`organizations.id` is the root of tenant scoping. `documents`, `verification_runs` and
`api_keys` carry `organization_id` directly; `citations`, `claims`, `evidence` and
`judge_calls` reach it transitively through their parent row's foreign key chain
(`citation -> verification_run -> organization`). Every repository method that lists or
fetches a tenant-scoped row takes the caller's `organization_id` as a required parameter
and filters by it in the query itself, never as an afterthought check on the result; a
membership row that does not match the requested organization produces a 404, not a 403,
so a client cannot distinguish "exists in another org" from "does not exist" (AC10). The
one deliberately shared, non-tenant-scoped table is `source_cache`: DOI metadata is public
fact, not an organization's private data, so it has no `organization_id` column at all.

## The admin API surface

Every endpoint lives under `/api/v1`, documented in [openapi.yaml](../api/openapi.yaml) and
served interactively at `/docs`. Routers are HTTP-only (parse, call the service, shape the
response); no router imports a model or issues a query directly. Mutations go through a
single consistent error envelope (`core/errors.py`): `{"error": {"code", "message",
"details"}}`, never a bare stack trace.

## The Python SDK and CLI

`sdk/python/src/citationguard_sdk` wraps the admin API behind
`CitationGuard(api_url, api_key, org_id)`, exposing `verify(document, checks=...)` and
`verify_doi(doi)` as the brief's own proposed shape. `sdk/python/src/citationguard_cli`
(the `citationguard-cli` console script) layers `init` (sign in, mint and store an API
key), `verify`, `verify-doi` and `report export` on top of the SDK, storing credentials
locally rather than asking for them on every command. Neither package touches the database
or imports anything from `apps/api`; both are ordinary HTTP clients, so a user can `pip
install` the SDK alone against a running CitationGuard server with no other part of this
repository present.
