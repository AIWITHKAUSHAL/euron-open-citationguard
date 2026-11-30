variable "region" {
  description = "AWS region."
  type        = string
}

variable "environment" {
  description = "Environment tag."
  type        = string
  default     = "dev"
}

variable "extra_tags" {
  description = "Tags added to every resource."
  type        = map(string)
  default     = {}
}

variable "name_prefix" {
  description = "Prefix for every resource name (at most 24 characters). A full word, never a short abbreviation like \"cg-\" (a sibling project in this program hit an AWS reserved-prefix collision with a short prefix)."
  type        = string
  default     = "citationguard-dev"
}

variable "hostname" {
  description = "Public host name of the deployment, e.g. citationguard-dev.example.com."
  type        = string
}

variable "certificate_arn" {
  description = "ACM certificate in the same region covering hostname."
  type        = string
}

variable "route53_zone_id" {
  description = "Hosted zone for the hostname alias record. Null: create the CNAME yourself (load_balancer_dns_name output)."
  type        = string
  default     = null
}

variable "image_tag" {
  description = "Image tag to deploy (the git commit or a release)."
  type        = string
}

variable "alarm_email" {
  description = "Alarm notification address."
  type        = string
  default     = null
}

variable "api_extra_environment" {
  description = "Extra api/worker environment (e.g. SOURCE_CONTACT_EMAIL, CROSSREF_API_BASE_URL). Never secrets."
  type        = map(string)
  default     = {}
}

variable "db_instance_class" {
  description = "RDS instance class."
  type        = string
  default     = "db.t4g.small"
}

variable "cache_node_type" {
  description = "ElastiCache node type."
  type        = string
  default     = "cache.t4g.micro"
}

variable "metrics_allowed_cidrs" {
  description = "Source CIDRs allowed to scrape /metrics through the load balancer."
  type        = list(string)
  default     = []
}

variable "verification_failure_threshold" {
  description = "Verification run failures per 5 minutes that raise an alarm. Null: no alarm."
  type        = number
  default     = null
}
