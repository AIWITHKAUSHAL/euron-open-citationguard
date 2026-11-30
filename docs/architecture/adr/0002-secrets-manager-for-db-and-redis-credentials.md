# ADR-0002: Secrets Manager seals DATABASE_URL and REDIS_URL, injected as ECS task secrets

- **Status:** Accepted
- **Date:** 2026-11-17

## Context

`DATABASE_URL` and `REDIS_URL` both carry a password inline (`postgresql+asyncpg://user:pass@host/db`,
`redis://:pass@host/0`). A plain ECS task definition environment variable is visible to
anyone who can read the task definition through the AWS console or API, including in
CloudTrail and in `aws ecs describe-task-definition` output, with no separate audit trail
for who actually read the secret value.

## Decision

The `secrets` Terraform module creates one Secrets Manager entry (`<prefix>/connections`)
holding both `DATABASE_URL` and `REDIS_URL` as JSON keys, populated from the `database` and
`cache` modules' own outputs so the values are never typed by hand into `terraform.tfvars`.
The `service` module's ECS task definitions reference each key through the `secrets` block
(`valueFrom = "<secret arn>:<key>::"`, not `environment`), so the ECS agent injects the
resolved value into the container at start time and the task definition itself never
contains the plaintext. The execution role is granted `secretsmanager:GetSecretValue`
scoped to exactly that one secret ARN, and needs no `kms:Decrypt` statement since the
secret is sealed with the default AWS-managed key, not a customer-managed one
([ADR-0001](0001-no-aws-dependency-beyond-postgres-redis.md)).

## Consequences

**Good**
- The plaintext connection string never appears in a task definition, in `terraform plan`
  output committed anywhere, or in CloudTrail's `RunTask` event; only the secret ARN does.
- Rotating a database or Redis password means updating the Secrets Manager entry and
  restarting the tasks, not editing and redeploying a task definition.
- `checkov` and the AWS Foundational Security checks both flag plaintext credentials in
  task definitions; using `secrets` instead of `environment` for these two variables keeps
  the scan clean without a suppression.

**Bad / caveats**
- One more moving part locally: `local-floci` provisions the same two Secrets Manager
  entries against Floci so `make up`'s Terraform step exercises the identical module, even
  though the local Compose stack also reads `deploy/compose/.env` directly for the
  container processes that are not running under ECS.

## Alternatives considered

- **Plain ECS task definition environment variables.** Rejected: visible in the task
  definition and CloudTrail, and flagged by checkov.
- **A dedicated `kms`-backed envelope encryption scheme for these two values.** Rejected:
  Secrets Manager already encrypts at rest with an AWS-managed key and integrates directly
  with the ECS `secrets` block; a bespoke KMS envelope would add a module
  ([ADR-0001](0001-no-aws-dependency-beyond-postgres-redis.md)) for no capability Secrets
  Manager does not already provide here.
