# Deploy to AWS

```bash
cd infra/terraform/envs/aws-dev        # or aws-prod
cp terraform.tfvars.example terraform.tfvars
terraform init
terraform apply -target=module.ecr
# build and push the api and web images to the repositories ecr created, then:
terraform apply
```

This provisions:

- A VPC with public and private subnets across multiple availability zones, NAT gateways
- RDS PostgreSQL (`database`)
- ElastiCache Redis (`cache`)
- A Secrets Manager entry sealing `DATABASE_URL` and `REDIS_URL`, injected into every ECS
  task's `secrets` block (`secrets`, see
  [ADR-0002](../architecture/adr/0002-secrets-manager-for-db-and-redis-credentials.md))
- ECR repositories for the api and web images (`ecr`)
- ECS Fargate services for api, worker and web behind an ALB (`service`)
- CloudWatch log groups, metrics and alarms (`observability`)

There is no `kms` or `storage` module: CitationGuard has no per-record secret to seal and
no object storage dependency of its own (see
[ADR-0001](../architecture/adr/0001-no-aws-dependency-beyond-postgres-redis.md)). The
`aws-dev` and `aws-prod` environments compose the same modules at different scale
(`aws-dev` favors a smaller, cheaper footprint for development use).

## Before you apply

- Fill `terraform.tfvars` from `terraform.tfvars.example`: region, name prefix, and any
  environment-specific sizing.
- Configure a remote state backend from `backend.tf.example` for anything beyond a single
  operator's local state; the example is not wired in by default so a first-time `terraform
  init` never silently writes to a backend nobody configured.
- Set the judge provider's API key and `SOURCE_CONTACT_EMAIL` as plain environment
  variables on the `api` and `worker` task definitions (through the `service` module's
  `app_env` input), since neither is a per-record application secret CitationGuard seals
  itself (see [configuration.md](configuration.md)).

## Running migrations

The `service` module includes a one-off `migrate` ECS task definition, run with
`citationguard migrate` before the api and worker tasks pick up a new schema version, the
same convention this program's other projects use for their release process. Never run
Alembic against a shared database outside this controlled path.

## Verifying before you apply to a real account

Every environment passes `terraform validate`, `tflint` and `checkov` as part of this
project's release gate (see [testing.md](testing.md#infrastructure)), and the full
`aws-dev` environment is planned, applied, re-planned with no diff, and destroyed against a
throwaway Floci (`make tf-aws-on-floci`) before any release. This program's own standing
rule is that nothing is ever applied to a real AWS account by Claude Code; a human decides
when and whether to run `terraform apply` against a real account, with real credentials,
after reviewing the plan.

## Security model on AWS

See [security.md](../architecture/security.md#infrastructure) for the private-subnet,
TLS-at-the-edge and least-privilege IAM posture, and
[threat-model.md](../architecture/threat-model.md) for the full threat walkthrough.
