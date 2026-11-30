output "primary_endpoint_address" {
  description = "Primary endpoint hostname."
  value       = aws_elasticache_replication_group.this.primary_endpoint_address
}

output "replication_group_id" {
  description = "Replication group id (CloudWatch dimension prefix)."
  value       = aws_elasticache_replication_group.this.id
}

output "member_clusters" {
  description = "Node ids (CloudWatch CacheClusterId dimension)."
  value       = sort(tolist(aws_elasticache_replication_group.this.member_clusters))
}

output "security_group_id" {
  description = "Cache security group; consumers add ingress rules against it."
  value       = aws_security_group.cache.id
}

output "connection_url" {
  description = "REDIS_URL for the API (rediss://, TLS + AUTH). Sealed by the secrets module (aws-dev, aws-prod) and injected through the ECS task definition's `secrets` field."
  value       = local.redis_url
  sensitive   = true
}
