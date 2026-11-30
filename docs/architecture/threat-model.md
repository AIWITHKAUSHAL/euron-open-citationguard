# Threat model

STRIDE-style walkthrough of CitationGuard's actual attack surface: the admin API, the
dashboard, the worker's calls to Crossref and a judge provider, and the AWS deployment.
Mitigations reference real code and Terraform; see [security.md](security.md) for the
defenses themselves.

## Assets

- Organization data: documents, their text, extracted citations and claims, verification
  results, judge call transcripts.
- Credentials: user passwords (hashed), dashboard sessions, API keys, the judge provider's
  own API key, `DATABASE_URL`/`REDIS_URL`.
- Availability: the ability to queue and complete verification runs.

## Actors

| Actor | Access | Trust |
| --- | --- | --- |
| Dashboard user | Browser session, scoped to their organizations | Trusted for their own organization's data only |
| API key holder (SDK, CLI, CI) | Bearer key, scoped to one organization and role | Same as a dashboard user with that role, no session cookie |
| A member of another organization | A valid account, zero membership in the target organization | Untrusted for the target organization's data |
| An unauthenticated network attacker | No credentials | Fully untrusted |
| A compromised judge or source provider | The network path the worker calls out to | Untrusted beyond "returns some HTTP response" |

## Threats and mitigations

### Spoofing

| Threat | Mitigation |
| --- | --- |
| Forged session cookie | HS256 signature with a server-side secret; `Settings.guard()` refuses a demo secret in production |
| Replayed or stolen API key | Stored as a peppered HMAC, never recoverable from the database; `revoked_at` and `expires_at` enforced on every request; revocation takes effect on the next request, no caching window |
| Cross-organization impersonation via a valid-looking organization id | Every repository call filters by the caller's actual membership, not a client-supplied organization id taken at face value |

### Tampering

| Threat | Mitigation |
| --- | --- |
| A past verification run's results edited after the fact | Runs and their citations, claims and evidence are insert-only once a run completes; a re-verification is a new run, never an update (ADR-0003) |
| Audit log rows altered or deleted | A database rule refuses `UPDATE` and `DELETE` on `audit_log` |
| A judge response manipulated in transit | Judge provider calls are over TLS to the configured base URL; a malformed or out-of-vocabulary response is treated as a parse failure, never silently coerced into a valid state |

### Repudiation

| Threat | Mitigation |
| --- | --- |
| "I never ran that verification" / "the judge never said that" | `judge_calls` stores the verbatim raw request and response; `audit_log` records every run and every judge-response reveal with the acting user and IP |
| A membership or API key change denied after the fact | Every mutation to memberships and API keys is audited with `actor_id`, `actor_email` and `details` |

### Information disclosure

| Threat | Mitigation |
| --- | --- |
| Enumerating valid email addresses via login timing or error differences | `verify_password` always performs the argon2 check against a real dummy hash; the error message is the same ("Email or password is incorrect") whether the email exists or not |
| Reading another organization's documents, runs or audit log by guessing an id | Every lookup filters by the caller's organization id; a mismatch returns 404, not 403, so existence itself is not disclosed (AC10) |
| A document's text or a claim's evidence leaking through logs | Structured logs carry request metadata (method, path, status, latency, request id), never request or response bodies |
| `DATABASE_URL`/`REDIS_URL` visible in a task definition | Sealed in Secrets Manager, injected via the ECS `secrets` block (ADR-0002) |

### Denial of service

| Threat | Mitigation |
| --- | --- |
| Credential-stuffing a login endpoint | Per-IP rate limiting (20 requests per minute) in Redis, independent of the Postgres-backed per-account lockout, which still applies if Redis is down |
| A pathological document (huge text, thousands of citations) starving the worker | `FOR UPDATE SKIP LOCKED` means one slow run never blocks other workers from claiming other queued runs; a hard document-size limit is a reasonable roadmap addition if this becomes a real operational issue |
| A slow or hanging Crossref/judge provider stalling a run indefinitely | A citation or claim that cannot be resolved or classified within the pipeline's own handling is recorded `inconclusive`/`broken` rather than left in an indefinite pending state that blocks the rest of the run |

### Elevation of privilege

| Threat | Mitigation |
| --- | --- |
| A `member`-role API key performing an `owner`-only action (revoking another key, changing roles) | Role is checked server-side per organization on every mutating endpoint, never inferred from the client |
| A viewer role writing data | `viewer` is enforced as read-only in the service layer for every mutating endpoint |
| CSRF turning a signed-in user's browser into an attacker's proxy | Required `X-CitationGuard-CSRF` header on every cookie-authenticated mutation, which a cross-origin page cannot attach without a CORS preflight the allowlist refuses |

## Residual risks (0.1.0, honestly stated)

- **A compromised judge provider API key** could be used outside CitationGuard until
  rotated; CitationGuard does not seal or rotate this key itself, since it is an operator
  environment variable, not an application secret (see
  [ADR-0001](adr/0001-no-aws-dependency-beyond-postgres-redis.md)). Rotating it is an
  operational task documented in [operations.md](../guides/operations.md).
- **A malicious document's text could attempt prompt injection against the judge.** The
  judge Protocol only ever receives the rendered rubric prompt
  (`JudgeProvider.complete`'s docstring states this explicitly): it has no access to the
  document's other fields or to any tool, so an injected instruction inside a claim's own
  text cannot smuggle itself into anything beyond that one classification call's response,
  which is itself validated against a fixed vocabulary (`_VALID_STATUSES`) and discarded as
  a parse failure if it is not one of them.
- **No per-document size limit in 0.1.0.** An operator running an internet-facing,
  unauthenticated-upload deployment (not the default; uploads require an authenticated
  session or API key) should still consider a reverse-proxy body-size limit, since
  CitationGuard itself does not yet impose one.
- **Rate limiting is comprehensive on login, not yet on every verification-run creation
  endpoint.** A compromised or careless API key could queue many runs quickly; the worker's
  one-row-at-a-time claiming keeps this from starving other organizations' runs
  indefinitely, but a per-key run-creation rate limit is a reasonable roadmap addition.
