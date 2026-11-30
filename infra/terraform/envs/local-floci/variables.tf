variable "endpoint" {
  description = "Emulator endpoint. http://floci:4566 inside compose, http://localhost:5966 from the host (project 19's floci port)."
  type        = string
  default     = "http://localhost:5966"
}

# No name_prefix variable: this environment applies no modules (see main.tf), so there
# is nothing yet to name. When a genuine Floci-backed AWS dependency is added here, name
# it citationguard-floci-dev, a full word, never a short abbreviation like "cg-" (a
# sibling project in this program hit an AWS reserved-prefix collision with a short
# prefix); scripts/tf-aws-on-floci.sh already uses this exact name_prefix for aws-dev.
