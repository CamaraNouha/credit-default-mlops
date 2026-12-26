output "cluster_name" {
  value = google_container_cluster.autopilot.name
}

output "region" {
  value = var.region
}

output "workload_identity_provider" {
  description = "À copier dans la variable GitHub GCP_WIF_PROVIDER"
  value       = google_iam_workload_identity_pool_provider.github.name
}

output "deployer_service_account" {
  description = "À copier dans la variable GitHub GCP_DEPLOYER_SA"
  value       = google_service_account.deployer.email
}

output "get_credentials_command" {
  value = "gcloud container clusters get-credentials ${google_container_cluster.autopilot.name} --region ${var.region} --project ${var.project_id}"
}


output "ml_bucket" {
  description = "Bucket ML : remote DVC (dvc/), MLflow (mlflow/) et modèles promus (models/)"
  value       = "gs://${google_storage_bucket.ml.name}"
}