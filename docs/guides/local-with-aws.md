# Local containers against real AWS

CitationGuard's own AWS footprint is narrower than a project that seals per-record secrets
or writes to object storage: the only genuine AWS dependency beyond compute is RDS
PostgreSQL, ElastiCache Redis, and Secrets Manager for their two connection strings (see
[ADR-0001](../architecture/adr/0001-no-aws-dependency-beyond-postgres-redis.md)). There is
no KMS sealing and no S3 storage path to exercise locally against real AWS, unlike a
project with a provider-key-sealing or export-to-S3 feature.

`make up-aws` is reserved in the Makefile for running the api, worker and web containers
against a real RDS/ElastiCache pair instead of local Postgres and Redis containers, the
same idea as pointing any twelve-factor app at managed infrastructure by changing
`DATABASE_URL`/`REDIS_URL` alone. It needs `deploy/compose/.env.aws` (copied from
`deploy/compose/.env.aws.example`, filled with the real `DATABASE_URL` and `REDIS_URL` a
`terraform apply` of the `database` and `cache` modules outputs) and a
`deploy/compose/compose.aws.yaml` overlay selecting those values instead of the local
containers. Provisioning that overlay and the example file is deploy-configuration work
outside this documentation pass's own scope; `make up-aws` reports a clear error naming the
missing file if it is run before they exist.

The only thing an AWS-backed run would exercise that Floci-backed `make up` does not is the
actual network path to RDS and ElastiCache (TLS, security groups, real latency); the
application code itself makes no branching decision based on `CITATIONGUARD_CLOUD=aws`
beyond the boot guard that refuses the mock service URLs in that mode (see
[configuration.md](configuration.md#notes)).

## What `make tf-aws-on-floci` already proves without this

`make tf-aws-on-floci` (see [testing.md](testing.md#aws-environment-on-floci)) plans,
applies, re-plans and destroys the complete `aws-dev` Terraform environment, including the
`network`, `database`, `cache`, `secrets`, `ecr`, `service` and `observability` modules,
against a throwaway Floci. That already proves every module is internally consistent and
converges; what it does not prove is the real RDS/ElastiCache network path above, which is
the only reason to reach for `make up-aws` instead.
