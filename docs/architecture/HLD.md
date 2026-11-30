# High-Level Design

This document describes what Euron Open CitationGuard is made of, how the pieces talk to
each other, and how the system behaves under load and failure. The module-level detail is
in the [Low-Level Design](LLD.md), the tables in the [Data Model](data-model.md), the
verification pipeline's own correctness argument in
[Verification Methodology](verification-methodology.md), and the reasoning behind each
major choice in the [ADRs](adr/README.md).

- [Goals and non-goals](#goals-and-non-goals)
- [System context](#system-context)
- [Containers](#containers)
- [Component responsibilities](#component-responsibilities)
- [The verification pipeline](#the-verification-pipeline)
- [Main flows](#main-flows)
- [Caching and query layers](#caching-and-query-layers)
- [Deployment topology](#deployment-topology)
- [Scalability](#scalability)
- [Availability and failure modes](#availability-and-failure-modes)
- [Security summary](#security-summary)
- [Observability](#observability)
- [Key design decisions](#key-design-decisions)

## Goals and non-goals

CitationGuard checks whether a document's citations are real and whether the sources they
point to actually support the specific claims attributed to them. A citation existing is
not the same as a citation being true: the name is the contract, and this system verifies
both, with the exact evidence behind every verdict, never a bare score.

**Goals**

| # | Goal | How it is met |
| - | ---- | ------------- |
| G1 | `make up` runs the whole system with no AWS account and no provider keys | Docker Compose, Floci for S3/Secrets Manager, a mock source-metadata service and a mock judge provider, both swappable for the real Crossref API and a real model provider by base URL alone |
| G2 | A citation's existence is settled without ever needing a model call | Deterministic checks first: DOI resolution, URL liveness, metadata consistency, retraction flagging, all before any claim judgment |
| G3 | A claim verdict is never produced from the citation's own text alone | The evidence engine retrieves the real source's abstract and metadata from Crossref (or the mock) before any claim is classified |
| G4 | A judge never silently favors text from its own model family | Judge calls default to a provider family different from whatever the document declares as its own generation source, with a visible same-family warning when they match |
| G5 | A verdict is never a single pass/fail | Six explicit claim states (verified, partially supported, unsupported, contradicted, invalid citation, inconclusive), every one distinct and never conflated |
| G6 | Every verdict is auditable, not a trust-me number | The retrieved evidence passage and the judge's raw request/response are stored alongside every claim and shown on the same screen as the verdict |
| G7 | Editing a document never loses history | Re-running verification creates a new `VerificationRun` version; past runs are immutable and comparable |
| G8 | One deployment serves many organizations safely | `organization_id` on every tenant-scoped table, enforced structurally in the repository layer, never per-route discipline |

**Non-goals**

- **Quote verification and citation-style validation (APA, MLA, Chicago, IEEE, and so on).**
  0.1.0 ships the brief's own closing recommendation (Citation Validator, Claim Evidence
  Checker, Document Verification Report); style-specific parsing is roadmap
  ([PLAN.md](../PLAN.md#roadmap-not-010)).
- **A RAG-faithfulness library.** Ragas, DeepEval and TruLens answer "is this answer
  consistent with context the system already retrieved and controls." CitationGuard
  answers a different question: is the citation itself real, and does what it actually
  says support the claim, checked against an independent external source. See
  [PLAN.md](../PLAN.md#why-not-a-rag-faithfulness-library).
- **PDF/DOCX ingestion.** 0.1.0 accepts plain text and Markdown only.
- **A hosted service.** CitationGuard is self-hosted and MIT licensed; there is no managed
  tier in 0.1.0.

## System context

C4 level 1: CitationGuard and the actors around it.

```mermaid
flowchart LR
  author["Document author or reviewer<br/>(dashboard user)"]
  ci["CI pipeline or script<br/>(Python SDK, CLI)"]
  cg["Euron Open CitationGuard<br/>(one deployment, many organizations)"]
  crossref["Crossref REST API<br/>DOI metadata and retraction status"]
  web_sources["Cited web pages<br/>plain URL liveness checks"]
  judge["Judge model provider<br/>OpenAI or Anthropic-compatible API"]
  aws["AWS account services<br/>RDS, ElastiCache, S3, Secrets Manager, CloudWatch"]

  author -- "upload, review, re-verify" --> cg
  ci -- "verify(document), verify_doi" --> cg
  cg -- "DOI resolution, retraction status" --> crossref
  cg -- "HEAD/GET liveness" --> web_sources
  cg -- "claim classification prompts" --> judge
  cg -- "runs on" --> aws
```

## Containers

C4 level 2: the deployable units and their stores. The API image runs the admin API, the
worker and the one-off CLI (`citationguard serve|worker|migrate|seed-demo`); the web image
runs the dashboard.

```mermaid
flowchart TB
  subgraph clients["Clients"]
    browser["Dashboard users<br/>browser"]
    sdk["Scripts and CI<br/>Python SDK, citationguard-cli"]
  end

  subgraph plane["Application plane"]
    web["web<br/>Next.js 15 standalone<br/>(apps/web)"]
    api["api<br/>FastAPI, uvicorn workers<br/>/api/v1<br/>(apps/api)"]
    worker["worker<br/>claims queued verification runs,<br/>extracts citations and claims,<br/>resolves sources, calls the judge"]
  end

  redis[("Redis 7<br/>run progress pub/sub,<br/>dashboard aggregate cache")]
  pg[("PostgreSQL 16<br/>organizations, documents, runs,<br/>citations, claims, evidence,<br/>judge calls, source cache, audit")]
  mocksource["mock-source<br/>Crossref-shaped mock<br/>(local, CI, demo)"]
  mockai["mock-ai<br/>deterministic judge mock<br/>(local, CI, demo)"]
  crossref["Crossref API<br/>(production)"]
  judge_api["Judge provider API<br/>(production)"]

  sdk --> api
  browser --> web
  web -- "/api/* rewrites" --> api
  api --> redis
  api --> pg
  api -. "MOCK_SOURCE_URL unset" .-> crossref
  api -. "MOCK_SOURCE_URL set" .-> mocksource
  api -. "MOCK_AI_URL unset" .-> judge_api
  api -. "MOCK_AI_URL set" .-> mockai
  worker --> redis
  worker --> pg
  worker -. "same base-url switch" .-> mocksource
  worker -. "same base-url switch" .-> mockai
```

## Component responsibilities

| Component | Code | Runs as | Owns | Never does |
| --------- | ---- | ------- | ---- | ---------- |
| Admin API | [`apps/api/src/citationguard`](../../apps/api/src/citationguard) domain packages | Inside every api process | Auth, organizations, documents, citations, claims, runs, reports, audit, API keys, health | Run the verification pipeline itself (queues it for the worker) |
| Worker | [`worker.py`](../../apps/api/src/citationguard/worker.py) | Separate process, same image (`citationguard worker`) | Claims queued `VerificationRun` rows (`FOR UPDATE SKIP LOCKED`), extracts citations and claims, resolves sources, retrieves evidence, calls the judge, writes results | Serve HTTP traffic |
| Citation parser and Crossref client | [`citations`](../../apps/api/src/citationguard/citations), [`sources`](../../apps/api/src/citationguard/sources) | Library imported by api, worker and the SDK | DOI/URL/reference-line extraction, Crossref resolution and its mock, the `source_cache`, retraction parsing | Classify a claim |
| Evidence engine and judge | [`claims`](../../apps/api/src/citationguard/claims), [`verifiers`](../../apps/api/src/citationguard/verifiers) | Library imported by the worker | Deterministic-first claim classification, the six-state rubric, same-family detection, the rubric version | Decide anything about citation existence (that is already settled before a claim is classified) |
| Dashboard | [`apps/web`](../../apps/web) | Next.js standalone server | Every screen in [PLAN.md](../PLAN.md#scope): Overview, Documents, Checker, Runs, Reports, Audit log, Settings | Hold a credential other than the httpOnly session cookie |
| Mock source and mock judge | [`apps/api/src/mocksource`](../../apps/api/src/mocksource), [`apps/api/src/mockai`](../../apps/api/src/mockai) | Compose services locally, in-process in unit tests | A deterministic Crossref-shaped API and a deterministic judge response set, so a verification run completes with no network access | Run in production (`guard()` refuses `CITATIONGUARD_CLOUD=aws` with either mock URL set) |
| Python SDK and CLI | [`sdk/python`](../../sdk/python) | Imported by scripts and CI, or run as `citationguard-cli` | `CitationGuard.verify(...)`, `verify_doi(...)`, report export; `citationguard-cli init/verify/verify-doi/report export` | Talk to the database directly; it only calls the admin API |

## The verification pipeline

A verification run follows one fixed order: free, deterministic checks settle what they
can before any model call, and a claim's evidence always exists before it is judged.

```
  upload (plain text or Markdown) -> pin a DocumentVersion
   -> queue a VerificationRun (Postgres, FOR UPDATE SKIP LOCKED)
   -> worker claims it
   -> extract citations (DOI pattern, bare URL, structured reference-line)
   -> for each citation:
        resolve deterministically first
          DOI -> Crossref (or mock): title/author/year consistency, retraction flag
          URL -> HTTP HEAD/GET liveness and redirect check
        unresolvable citation -> status invalid, its claims invalid_citation, zero judge calls
   -> extract factual claims near each resolved citation
   -> retrieve the evidence passage (resolved source's abstract and metadata)
   -> classify each claim into one of six states
        a judge call is made only for what a deterministic check could not already settle
        judge provider family compared against the document's declared source family
   -> store citations, claims, evidence and judge calls; mark the run completed
   -> report engine assembles the breakdown (and, if asked, a composite score alongside it)
```

Every step up to "extract factual claims" needs no model call at all; a document whose
every citation fails deterministic resolution completes with zero judge calls, which is
exactly what AC2 and AC5's `invalid_citation` boundary case assert. The step-by-step
version, with the actual function calls each step makes, is in
[LLD.md](LLD.md#the-verification-pipeline-step-by-step); the rubric and bias mitigation are
in [verification-methodology.md](verification-methodology.md).

## Main flows

### A citation that resolves and a claim that is verified

```mermaid
sequenceDiagram
    autonumber
    participant U as Dashboard user
    participant A as api
    participant PG as Postgres
    participant W as worker
    participant S as Crossref (or mock)
    participant J as Judge (or mock)

    U->>A: POST /api/v1/documents (upload)
    A->>PG: INSERT document, document_version
    U->>A: POST /api/v1/runs {document_version_id}
    A->>PG: INSERT verification_run (status=queued)
    W->>PG: claim run (FOR UPDATE SKIP LOCKED)
    W->>W: extract citations and claims
    W->>S: resolve DOI
    S-->>W: title, author, year, update-type
    W->>W: compare metadata, no retraction found: status=valid
    W->>S: fetch abstract (evidence passage)
    W->>J: classify claim against evidence
    J-->>W: {status: verified, reasoning}
    W->>PG: INSERT citation, claim, evidence, judge_call
    W->>PG: UPDATE verification_run status=completed
    U->>A: GET /api/v1/runs/{id}/report
    A-->>U: breakdown: every claim, its citation, its evidence
```

### A fabricated citation (zero judge calls)

The worker's DOI resolution gets a non-success response (or the mock service's deliberately
unresolvable test DOI). The citation is marked `invalid` immediately; every claim near it is
classified `invalid_citation` with no evidence retrieval and no judge call, since a
non-existent source has nothing to retrieve or judge. `test_citations.py::test_ac2_*` and
`test_claims.py::test_ac5_invalid_citation_needs_no_judge_call` assert the judge call count
stays at zero for this path.

### A retracted citation

The same Crossref response that resolves the DOI carries `update-type: retraction`. The
citation is marked `valid` (the reference is real) but flagged `is_retracted`, a distinct
and more specific finding than `invalid`: the source existed, was once valid, and was later
withdrawn. `test_sources.py::test_ac4_retraction_vs_invalid` asserts the two are never
merged into one status.

### Re-verification

Editing a document's text creates a new `DocumentVersion`; starting a new run always pins
exactly one version and never mutates a prior `VerificationRun`'s rows. The comparison
screen reads two completed runs by id and diffs their claim statuses; neither run is
altered by being compared. See [ADR-0003](adr/0003-versioned-reverification-never-overwrites.md).

## Caching and query layers

| Layer | What | Where | Key | TTL / invalidation |
| --- | --- | --- | --- | --- |
| Source metadata | Crossref lookups | Postgres `source_cache` (DOI keyed) + in-process 5 minute TTL | DOI | Re-fetched after TTL; a retraction flag is always re-checked on a new run, never served stale past 24 hours |
| Verification write path | Runs, citations, claims, evidence, judge calls | Postgres (source of truth) | run id, citation id, claim id | None; append-only per run |
| Dashboard aggregates | Overview counts, verdict distribution | Postgres query + Redis 15 second response cache | organization id, query params | Recomputed on demand, invalidated by a run completing |
| Live run progress | An in-progress run's per-citation status | Redis pub/sub relayed over the run detail screen's polling endpoint | run id | Not persisted; a reload re-fetches current state from Postgres |
| Dashboard server state | TanStack Query in the browser | Per resource | `staleTime` per view, invalidated on mutation |

Full detail, including the invalidation argument, is in
[caching.md](caching.md).

## Deployment topology

On AWS ([`infra/terraform/envs/aws-prod`](../../infra/terraform/envs/aws-prod)):

```mermaid
flowchart TB
  subgraph VPC["VPC, multiple availability zones"]
    subgraph Public["Public subnets"]
      alb["ALB, HTTPS"]
      nat["NAT gateway per AZ"]
    end
    subgraph Private["Private subnets"]
      api["ECS Fargate: api"]
      web["ECS Fargate: web"]
      worker["ECS Fargate: worker"]
      rds[("RDS PostgreSQL 16")]
      ec[("ElastiCache Redis")]
    end
  end
  sm["Secrets Manager<br/>DATABASE_URL, REDIS_URL"]
  cw["CloudWatch logs, metrics, alarms"]

  alb -- "/api/*, /healthz, /readyz" --> api
  alb -- "everything else" --> web
  api --> rds
  api --> ec
  worker --> rds
  worker --> ec
  api --> sm
  web --> sm
  worker --> sm
  api --> nat
```

CitationGuard has no genuine AWS dependency beyond Postgres, Redis and the credentials to
reach them: there is no object storage, no KMS and no queue service in 0.1.0's own domain,
so the Terraform has no `kms`, `secrets`-as-vault or `storage` module beyond the `secrets`
module that seals `DATABASE_URL` and `REDIS_URL` for the ECS task definitions (see
[ADR-0002](adr/0002-no-storage-kms-modules-only-secrets.md)). `aws-dev` is the same
composition at a smaller scale. Locally, `make up` runs the same images in Docker Compose
with Postgres and Redis as containers, and the mock source and mock judge services in place
of the real Crossref API and a real model provider. See [deploy-aws.md](../guides/deploy-aws.md)
and [quickstart-local.md](../guides/quickstart-local.md).

## Scalability

- **Stateless api and worker processes.** Every durable fact lives in Postgres; Redis holds
  only the dashboard aggregate cache and run-progress relay, neither of which a process
  needs to survive a restart. Any number of api and worker replicas can serve the same
  deployment.
- **Verification runs claim atomically.** `FOR UPDATE SKIP LOCKED` on queued runs means
  multiple worker replicas never process the same run twice and never block each other on
  an unrelated run.
- **Source metadata is cached once, shared across organizations.** A DOI's Crossref
  metadata is public fact, not tenant data, so the `source_cache` table is shared: a second
  organization verifying a citation another organization already resolved does not refetch
  it within the staleness window.
- **Deterministic checks are cheap and run first.** A document whose citations are all
  invalid completes a run with zero judge calls and zero evidence retrievals, so cost and
  latency scale with how many citations genuinely need a judge, not with document size
  alone.

## Availability and failure modes

| Failure | Behavior |
| ------- | --------- |
| Redis unreachable | Dashboard aggregates fall back to a direct Postgres query (slower, still correct); live run-progress relay degrades to the next poll reading Postgres directly. `/readyz` reports the Redis check failed. |
| Postgres unreachable | The admin API and the worker cannot function; `/readyz` reports 503. No verification run can be queued or claimed. |
| Crossref (or the judge provider) unreachable or slow | The affected citation's resolution, or the affected claim's classification, is recorded `inconclusive`, a distinct and weaker finding than `invalid` or `contradicted`, never conflated with either (AC5). The run still completes; other citations and claims in the same run are unaffected. |
| Worker down | Queued runs accumulate but are never lost (they stay `queued` in Postgres); the dashboard shows them pending. Resuming the worker drains the backlog in submission order. |
| A judge response is unparseable | The classification raises rather than silently defaulting to some state; the run records the failure on that claim and the rest of the run proceeds (see [judge.py](../../apps/api/src/citationguard/verifiers/judge.py)). |

## Security summary

Dashboard users sign in with argon2-hashed passwords and an httpOnly session cookie;
cookie-authenticated mutations require a CSRF header. API keys are stored as a hash under a
server-side pepper and scope to one organization and one role. Every tenant-scoped table
carries `organization_id`, checked by the repository layer on every query, never by
per-route discipline. `DATABASE_URL` and `REDIS_URL` are sealed in Secrets Manager on AWS
and injected as ECS task secrets, never baked into an image or a plain environment
variable. Production refuses to boot with demo secrets (`Settings.guard`). Details in
[security.md](security.md); threats and residual risks in [threat-model.md](threat-model.md).

## Observability

- **Logs:** one JSON line per request with method, path, status, latency and request id.
- **Metrics:** Prometheus `/metrics` on the api: verification runs by status, citations by
  resolution status, claims by classification state, judge calls by provider and
  same-family flag, request latency.
- **Probes:** `/healthz` (liveness, no dependencies) and `/readyz` (Postgres and Redis).
- **Audit:** an append-only `audit_log` row for every verification run, every judge-response
  reveal, and every mutation to organization membership or API keys.

## Key design decisions

| Decision | ADR |
| -------- | --- |
| No kms, secrets-as-vault or storage modules; only `secrets` for DB and Redis credentials | [ADR-0001](adr/0001-no-aws-dependency-beyond-postgres-redis.md) |
| Secrets Manager seals DATABASE_URL and REDIS_URL, injected as ECS task secrets | [ADR-0002](adr/0002-secrets-manager-for-db-and-redis-credentials.md) |
| Versioned re-verification never overwrites a past run | [ADR-0003](adr/0003-versioned-reverification-never-overwrites.md) |
| Cross-family judge by default, with a visible same-family warning | [ADR-0004](adr/0004-cross-family-judge-bias-mitigation.md) |
| Six explicit claim states, never a single pass/fail | [ADR-0005](adr/0005-six-state-claim-classification.md) |
| Deterministic checks always run before any judge call | [ADR-0006](adr/0006-deterministic-first-verification.md) |
| Python and FastAPI for the API, Next.js for the dashboard | [ADR-0007](adr/0007-python-fastapi-and-nextjs.md) |
