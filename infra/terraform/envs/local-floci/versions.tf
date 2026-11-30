terraform {
  required_version = ">= 1.10.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.70"
    }
  }
}

# Every service endpoint points at the emulator. Credentials are the emulator's
# documented dummy values; nothing here can reach a real AWS account.
provider "aws" {
  region                      = "us-east-1"
  access_key                  = "test"
  secret_key                  = "test"
  skip_credentials_validation = true
  skip_metadata_api_check     = true
  s3_use_path_style           = true

  endpoints {
    sts = var.endpoint
    iam = var.endpoint
  }

  default_tags {
    tags = {
      Project     = "euron-open-citationguard"
      Environment = "local"
      ManagedBy   = "terraform"
    }
  }
}
