# ADR-0001: No kms, secrets-as-vault or storage modules; the app has no genuine AWS dependency beyond Postgres and Redis

- **Status:** Accepted
- **Date:** 2026-11-16

## Context

This program's standard Terraform module set (section 0 of the top-level CLAUDE.md) covers
every AWS-shaped resource a project might need: network, database, cache, object storage,
encryption keys, a secrets vault, queues, mail, ECS services and observability. Several
sibling projects (TokenShield sealing provider API keys with KMS, SecretGuard reading
object storage) have a genuine dependency on most of that list.

CitationGuard's own domain does not. It stores no provider API keys that need envelope
encryption (the judge provider's own API key is an operator-supplied environment variable,
not a per-record secret CitationGuard seals and unseals), exports no large report files to
object storage (reports are JSON/CSV generated on demand from Postgres rows, never a
multi-megabyte blob), and has no background queue separate from Postgres (a
`VerificationRun` is queued as a Postgres row and claimed with `FOR UPDATE SKIP LOCKED`,
the same pattern TokenShield's own usage drain does not need a dedicated queue service for
either).

## Decision

CitationGuard's Terraform ships exactly the modules its application code actually needs:
`network`, `database` (RDS Postgres), `cache` (ElastiCache Redis), `ecr`, `service` (ECS
Fargate api, worker, web behind an ALB), `observability`, and `secrets`, used narrowly to
seal `DATABASE_URL` and `REDIS_URL` for injection into the ECS task definitions (see
[ADR-0002](0002-secrets-manager-for-db-and-redis-credentials.md)). No `kms` module (nothing
in the app encrypts a per-record secret), no storage/`s3` module (nothing in the app writes
a blob outside Postgres), and no queue module (the verification queue is a Postgres table,
not a separate AWS queue service).

## Consequences

**Good**
- Fewer resources to provision, fewer IAM policies to get right, a smaller attack surface,
  and a Terraform tree a new contributor can read end to end without wondering why a KMS
  key exists for nothing that uses it.
- `aws-dev` and `aws-prod` still validate, lint and pass checkov cleanly, and the full
  `aws-dev` environment applies, re-plans with no diff, and destroys cleanly against Floci
  (`make tf-aws-on-floci`), proving the smaller module set is still complete, not merely
  smaller.

**Bad / caveats**
- If a later roadmap feature needs real object storage (large PDF uploads beyond 0.1.0's
  plain text and Markdown scope) or a secret CitationGuard itself must seal (a per-tenant
  judge API key stored on the organization, rather than an operator-wide environment
  variable), this decision is revisited and a `storage` or `kms` module is added then, not
  speculatively now.

## Alternatives considered

- **Ship the full module set for consistency with sibling projects, unused.** Rejected:
  an unused KMS key or S3 bucket in a public reference repository invites a reader to
  wonder what it protects, and an empty module is dead weight a new contributor still has
  to read past.
- **Use SQS or EventBridge for the verification queue.** Rejected: Postgres `FOR UPDATE
  SKIP LOCKED` is already the durable source of truth for a `VerificationRun`'s state, and
  a second queue would mean keeping two systems' views of "which runs are pending" in sync
  for no correctness benefit at this scale.
