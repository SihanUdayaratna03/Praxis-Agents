terraform {
  required_version = ">= 1.6"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }
}

provider "aws" {
  region = var.region

  default_tags {
    tags = {
      project    = "praxis"
      managed_by = "terraform"
      purpose    = "openchoreo-demo"
      teardown   = "scripts/teardown-aws.sh"
    }
  }
}
