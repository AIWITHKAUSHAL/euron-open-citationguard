# Operations

## Processes

| Process | Command | Scale |
| --- | --- | --- |
| API | `citationguard serve` | Stateless; run as many replicas as traffic needs |
| Worker | `citationguard worker` | Run at least one, two for resilience. Each polls for queued runs and claims one at a time with `FOR UPDATE SKIP LOCKED`, so running more than one is always safe: they never claim the same run twice |
| Dashboard | Next.js standalone server | Stateless |
| Migrations | `citationguard migrate` | One-off before each release (ECS: the `migrate` task) |

### The worker loop

`worker.py`'s `_poll_once` claims at most one queued `VerificationRun` per iteration
(polling again immediately on success, sleeping `IDLE_POLL_S` seconds when the queue is
empty) and drives it through the full pipeline in
[LLD.md](../architecture/LLD.md#the-verification-pipeline-step-by-step): extract
citations, resolve each one, extract and classify claims, store evidence and judge calls,
mark the run completed or failed. The claim and the run happen in separate transactions so
the row lock that prevents double-claiming releases quickly even though running the
verification itself can take a while.

If no worker is running, uploads and run creation still succeed (they are just Postgres
inserts), but every run stays `queued` indefinitely until a worker starts.

## Health

| Endpoint | Meaning |
| --- | --- |
| `GET /healthz` | Liveness: the process answers, no dependency checks |
| `GET /readyz` | Readiness: Postgres and Redis both answer within 2 seconds, checked in parallel. 503 with per-dependency detail otherwise |
| `GET /metrics` | Prometheus exposition format (see below) |

## Metrics

`GET /metrics` on the api process exposes the standard `prometheus_client` process and
platform collectors (process CPU and memory, Python garbage collection, file descriptors)
today. Domain-specific counters (verification runs by status, citations by resolution
status, claims by classification state, judge calls by provider and same-family flag) are
a natural next addition and are the first thing to instrument before relying on `/metrics`
for alerting on verification throughput; until then, the audit log and the dashboard's own
Overview and Audit log screens are the operational source of truth for run and claim
volumes.

Logs are JSON lines, one per request, with method, path, status, latency and a request id.

## Routine tasks

- **Rotate a judge provider API key:** update the operator-level environment variable
  (`OPENAI_API_KEY` or the equivalent for the configured provider) and restart the api and
  worker processes. CitationGuard does not seal or return this key through any API
  response (see [security.md](../architecture/security.md#secrets-and-configuration)).
- **Rotate `SESSION_SECRET`:** signs everyone out immediately on their next request, since
  every existing token fails signature verification against the new secret.
- **Rotate `API_KEY_PEPPER`:** invalidates every existing API key's hash; issue new keys to
  every integration before rotating, or verification runs from the SDK and CLI will start
  failing authentication.
- **Rotate `DATABASE_URL`/`REDIS_URL` on AWS:** update the Secrets Manager entry the
  `secrets` module manages and restart the ECS services; see
  [ADR-0002](../architecture/adr/0002-secrets-manager-for-db-and-redis-credentials.md).
- **Clear a stuck account lockout:** fifteen minutes (`LOCKOUT` in `auth/service.py`)
  clears it automatically; an operator can also clear `locked_until` directly in Postgres.
- **Switch from the mock services to real providers:** unset `MOCK_SOURCE_URL` and
  `MOCK_AI_URL`; no code change or redeploy of a different image is needed, since both are
  read once at boot from the same `Settings` object the application code already uses.

## Backups

Postgres holds everything durable: organizations, documents, every verification run's
citations, claims, evidence and judge calls, and the append-only audit log. RDS automated
backups cover it. Redis holds only the dashboard aggregate cache and the live run-progress
relay, both disposable: losing Redis never loses a verification result, since every result
is written to Postgres before the run is marked completed.
