# DATABASE_URL and REDIS_URL, in Secrets Manager, so the ECS agent injects them into the
# api, worker and migrate containers (the service module's task definition `secrets`
# field) instead of the task definition carrying them as plain text. DescribeTaskDefinition
# then shows only valueFrom ARNs, never the database or cache password.
#
# CitationGuard's application code has no S3, KMS or Secrets Manager dependency of its
# own (see apps/api/src/citationguard/core/config.py), so there is no app-level secret
# (no SESSION_SECRET/API_KEY_PEPPER pair like TokenShield's or AgentEval's `secrets`
# module): this module exists only to seal the two connection strings the database and
# cache modules already generate. One combined secret, both keys, matching those sibling
# modules' `connections` secret.
#
# No kms module here either (CitationGuard has no genuine customer-managed-key
# requirement): the secret is sealed with the default AWS-managed key
# (aws/secretsmanager), which needs no kms:Decrypt grant on the execution role, only
# secretsmanager:GetSecretValue (see the service module's IAM).
resource "aws_secretsmanager_secret" "connections" {
  #checkov:skip=CKV2_AWS_57:Derived values; they change when the database or cache module rotates its credential, not on a schedule.
  #checkov:skip=CKV_AWS_149:No kms module: CitationGuard's application code has no KMS dependency (see apps/api/src/citationguard/core/config.py), so the default AWS-managed key is sufficient for this secret.
  name                    = "${var.name_prefix}/connections"
  description             = "CitationGuard connection URLs (PostgreSQL, Redis/Valkey)"
  recovery_window_in_days = var.recovery_window_in_days
}

resource "aws_secretsmanager_secret_version" "connections" {
  secret_id = aws_secretsmanager_secret.connections.id
  secret_string = jsonencode({
    DATABASE_URL = var.database_url
    REDIS_URL    = var.redis_url
  })
}

locals {
  ecs_secrets = [
    { name = "DATABASE_URL", valueFrom = "${aws_secretsmanager_secret.connections.arn}:DATABASE_URL::" },
    { name = "REDIS_URL", valueFrom = "${aws_secretsmanager_secret.connections.arn}:REDIS_URL::" },
  ]
}
