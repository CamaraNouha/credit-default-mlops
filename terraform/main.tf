# ---------------------------------------------------------------------------
# API nécessaires
# ---------------------------------------------------------------------------
locals {
  services = [
    "container.googleapis.com",      # GKE
    "iam.googleapis.com",            # comptes de service
    "iamcredentials.googleapis.com", # jetons temporaires
    "sts.googleapis.com",            # échange de jetons (Workload Identity Federation)
    "storage.googleapis.com",        # bucket ML (DVC, MLflow, modèles)
  ]
}

resource "google_project_service" "apis" {
  for_each           = toset(local.services)
  service            = each.value
  disable_on_destroy = false
}

# ---------------------------------------------------------------------------
# Cluster Kubernetes géré (GKE Autopilot)
# ---------------------------------------------------------------------------
resource "google_container_cluster" "autopilot" {
  name     = var.cluster_name
  location = var.region

  enable_autopilot = true

  # Permet `terraform destroy` après l'évaluation (sinon le cluster est protégé).
  deletion_protection = false

  release_channel {
    channel = "REGULAR"
  }

  depends_on = [google_project_service.apis]
}

# ---------------------------------------------------------------------------
# Identité de déploiement pour GitHub Actions (sans clé)
# ---------------------------------------------------------------------------
resource "google_service_account" "deployer" {
  account_id   = "github-deployer"
  display_name = "GitHub Actions - déploiement sur GKE"
  depends_on   = [google_project_service.apis]
}

# Droit minimal : déployer des objets Kubernetes dans le cluster, rien d'autre.
resource "google_project_iam_member" "deployer_gke" {
  project = var.project_id
  role    = "roles/container.developer"
  member  = "serviceAccount:${google_service_account.deployer.email}"
}

resource "google_iam_workload_identity_pool" "github" {
  workload_identity_pool_id = var.wif_pool_id
  display_name              = "GitHub Actions"
  depends_on                = [google_project_service.apis]
}

resource "google_iam_workload_identity_pool_provider" "github" {
  workload_identity_pool_id          = google_iam_workload_identity_pool.github.workload_identity_pool_id
  workload_identity_pool_provider_id = "github-provider"
  display_name                       = "GitHub OIDC"

  attribute_mapping = {
    "google.subject"       = "assertion.sub"
    "attribute.repository" = "assertion.repository"
    "attribute.ref"        = "assertion.ref"
  }

  # Seul CE dépôt, et seulement depuis la branche main, peut obtenir un accès.
  attribute_condition = "assertion.repository == '${var.github_repository}' && assertion.ref == 'refs/heads/main'"

  oidc {
    issuer_uri = "https://token.actions.githubusercontent.com"
  }
}

# Autorise les workflows du dépôt à agir en tant que github-deployer.
resource "google_service_account_iam_member" "deployer_wif" {
  service_account_id = google_service_account.deployer.name
  role               = "roles/iam.workloadIdentityUser"
  member             = "principalSet://iam.googleapis.com/${google_iam_workload_identity_pool.github.name}/attribute.repository/${var.github_repository}"
}


# ---------------------------------------------------------------------------
# Stockage ML : données versionnées (DVC), historique MLflow, modèles promus
# ---------------------------------------------------------------------------
resource "google_storage_bucket" "ml" {
  name                        = "${var.project_id}-ml"
  location                    = var.region
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"
  force_destroy               = true # terraform destroy supprime aussi son contenu

  # Garde les anciennes versions d'un fichier écrasé (ex. mlflow.db) : retour possible.
  versioning {
    enabled = true
  }

  lifecycle_rule {
    condition {
      num_newer_versions = 10
    }
    action {
      type = "Delete"
    }
  }

  depends_on = [google_project_service.apis]
}

# Le pipeline (réentraînement + CD) lit et écrit UNIQUEMENT dans ce bucket.
resource "google_storage_bucket_iam_member" "deployer_ml" {
  bucket = google_storage_bucket.ml.name
  role   = "roles/storage.objectAdmin"
  member = "serviceAccount:${google_service_account.deployer.email}"
}