output "connections_secret_arn" {
  description = "ARN of the JSON secret holding DATABASE_URL and REDIS_URL."
  value       = aws_secretsmanager_secret.connections.arn
}

output "ecs_secrets" {
  description = "Ready-made ECS container `secrets` entries: [{ name, valueFrom = \"<arn>:<key>::\" }]."
  value       = local.ecs_secrets
}
