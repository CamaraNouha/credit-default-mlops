terraform {
  required_version = ">= 1.6"

  required_providers {
    google = {
      source  = "hashicorp/google"
      version = ">= 6.0"
    }
  }

  # L'état est stocké dans Cloud Storage ; le nom du bucket est passé à `terraform init`.
  backend "gcs" {
    prefix = "credit-risk"
  }
}