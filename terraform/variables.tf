variable "project_id" {
  description = "Identifiant du projet Google Cloud"
  type        = string
}

variable "region" {
  description = "Région GCP du cluster"
  type        = string
  default     = "europe-west1"
}

variable "cluster_name" {
  description = "Nom du cluster GKE Autopilot"
  type        = string
  default     = "credit-risk-cluster"
}

variable "github_repository" {
  description = "Dépôt GitHub autorisé à déployer (propriétaire/nom)"
  type        = string
  default     = "CamaraNouha/credit-default-mlops"
}

variable "wif_pool_id" {
  description = "Identifiant du pool Workload Identity (à changer si on recrée après un destroy)"
  type        = string
  default     = "github-pool"
}