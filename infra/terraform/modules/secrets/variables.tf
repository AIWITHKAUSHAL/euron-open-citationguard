variable "name_prefix" {
  description = "Prefix for the secret name, e.g. citationguard-prod."
  type        = string
}

variable "recovery_window_in_days" {
  description = "Days a deleted secret stays recoverable. 0 deletes immediately (throwaway environments)."
  type        = number
  default     = 30
}

variable "database_url" {
  description = "DATABASE_URL (database module connection_url)."
  type        = string
  sensitive   = true
}

variable "redis_url" {
  description = "REDIS_URL (cache module connection_url)."
  type        = string
  sensitive   = true
}
