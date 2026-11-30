# ─────────────────────────────────────────────────────────────────────────────
# Local environment on the Floci AWS emulator.
#
# CitationGuard's application code has no AWS-API dependency at all: no object
# storage, no KMS, no queue service (the verification queue is Postgres FOR UPDATE SKIP
# LOCKED), no Secrets Manager (DATABASE_URL, REDIS_URL and provider API keys are plain
# env, see apps/api/src/citationguard/core/config.py and
# deploy/compose/compose.yaml). Every sibling project in this program that provisions
# an emulated-AWS overlay here does so because its app code calls an AWS API Floci can
# back (S3, KMS, Secrets Manager); CitationGuard's compose.yaml on its own is already
# the complete local stack, which is why deploy/compose/compose.floci.yaml is an
# intentionally empty overlay.
#
# This environment therefore applies no modules: there is nothing for Floci to
# provision. It exists, and validates, only so `make tf-validate` and
# `make tf-aws-on-floci` keep the same shape as every sibling project, and so a future
# AWS-API dependency (a TypeScript SDK's own API key store, a hosted tier, anything
# roadmap) has an environment ready to extend. RDS and ElastiCache (the two resources
# Floci cannot back) are provisioned by aws-dev and aws-prod only, which must validate,
# tflint and checkov cleanly; see docs/PLAN.md's IaC scope.
#
# By hand, against a running emulator:
#
#   terraform -chdir=infra/terraform/envs/local-floci init
#   terraform -chdir=infra/terraform/envs/local-floci apply -var endpoint=http://localhost:5966
# ─────────────────────────────────────────────────────────────────────────────
