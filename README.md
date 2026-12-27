# Risque Crédit — Scoring de défaut de paiement avec une chaîne MLOps complète

[![CI](https://github.com/CamaraNouha/credit-default-mlops/actions/workflows/ci.yml/badge.svg)](https://github.com/CamaraNouha/credit-default-mlops/actions/workflows/ci.yml)
[![CD](https://github.com/CamaraNouha/credit-default-mlops/actions/workflows/cd.yml/badge.svg)](https://github.com/CamaraNouha/credit-default-mlops/actions/workflows/cd.yml)
[![Réentraînement](https://github.com/CamaraNouha/credit-default-mlops/actions/workflows/retrain.yml/badge.svg)](https://github.com/CamaraNouha/credit-default-mlops/actions/workflows/retrain.yml)
[![Quality Gate](https://sonarcloud.io/api/project_badges/measure?project=CamaraNouha_credit-default-mlops&metric=alert_status)](https://sonarcloud.io/summary/new_code?id=CamaraNouha_credit-default-mlops)
[![Coverage](https://sonarcloud.io/api/project_badges/measure?project=CamaraNouha_credit-default-mlops&metric=coverage)](https://sonarcloud.io/summary/new_code?id=CamaraNouha_credit-default-mlops)
![Python](https://img.shields.io/badge/Python-3.11-blue)
![scikit--learn](https://img.shields.io/badge/scikit--learn-1.9-orange)
![FastAPI](https://img.shields.io/badge/FastAPI-0.168-009688)
![React](https://img.shields.io/badge/React-19-61DAFB)

Application web d'aide à la décision pour **analystes crédit**. À partir du profil d'un client
et de son historique de paiement sur 6 mois, un modèle de machine learning estime sa
**probabilité de défaut (PD)**, la traduit en décision métier (**accord, étude manuelle ou
refus**) et **explique les facteurs** qui ont pesé sur le score (SHAP).

Le projet couvre toute la chaîne : analyse des données, comparaison de modèles, API, interface
web, tests automatisés, intégration continue avec Quality Gate, image Docker, infrastructure
Terraform sur Google Cloud, déploiement continu sur Kubernetes avec retour arrière,
supervision Prometheus / Grafana, et réentraînement automatique avec DVC et MLflow.

**Application en ligne : http://35.195.144.76**

> Mini-projet du module DevOps & MLOps — cycle ingénieur en Intelligence Artificielle, ENIAD Berkane.

---

## Sommaire

- [Contexte métier](#contexte-métier)
- [Aperçu](#aperçu)
- [Résultats](#résultats)
- [Démarche data science](#démarche-data-science)
- [Architecture](#architecture)
- [Chaîne CI/CD](#chaîne-cicd)
- [Réentraînement automatique (DVC + MLflow)](#réentraînement-automatique-dvc--mlflow)
- [IA explicable (SHAP)](#ia-explicable-shap)
- [Supervision (Prometheus + Grafana)](#supervision-prometheus--grafana)
- [Démarrage rapide en local](#démarrage-rapide-en-local)
- [Tester](#tester)
- [Créer l'infrastructure et déployer](#créer-linfrastructure-et-déployer)
- [Revenir à la version précédente](#revenir-à-la-version-précédente)
- [Supprimer les ressources](#supprimer-les-ressources)
- [API](#api)
- [Structure du dépôt](#structure-du-dépôt)
- [Limites](#limites)
- [Données et crédits](#données-et-crédits)

---

## Contexte métier

Lorsqu'un client demande un crédit, la banque doit estimer le risque qu'il ne rembourse pas.
Ce projet reproduit le fonctionnement d'un **moteur de scoring** :

| Étape | Dans une banque | Dans ce projet |
|---|---|---|
| Données | Profil, historique interne, bureau de crédit | Profil + 6 mois de statuts de paiement, factures et remboursements |
| Score | Probabilité de défaut (PD) | `probabilite_defaut` renvoyée par l'API |
| Décision | Accord automatique / analyste / refus | 3 zones : **PD < 35 % → accord**, **35–60 % → étude manuelle**, **≥ 60 % → refus** |
| Justification | Motifs de refus communiqués au client | Route `/explain` : facteurs SHAP de chaque décision |
| Gouvernance | Fiche modèle, traçabilité, validation | Route `/model-card` : version, données, commit Git, run MLflow, métriques |
| Équité | Variables discriminatoires interdites | La variable **sexe est retirée** du modèle |

**Utilisateur cible** : un analyste crédit qui saisit le dossier d'un client et obtient en
quelques millisecondes un score, une décision, son explication et la version du modèle qui
l'a produite.

---

## Aperçu

| Analyse d'un client | Pourquoi ce score ? (SHAP) |
|---|---|
| ![Analyse](docs/screenshots/analyse-accord.png) | ![Explication SHAP](docs/screenshots/explication-shap.png) |

| Entrée invalide → erreur explicite | Modèle en service | Supervision Grafana |
|---|---|---|
| ![Erreur 422](docs/screenshots/erreur-422.png) | ![Fiche modèle](docs/screenshots/modele-en-service.png) | ![Grafana](docs/screenshots/grafana.png) |

- Formulaire en 3 étapes, avec exemples préremplis (« client fiable », « client à risque »).
- Jauge de risque dont les zones suivent les seuils renvoyés par l'API.
- Carte « Pourquoi ce score ? » : les 8 facteurs qui ont le plus pesé, en rouge s'ils
  augmentent le risque, en vert s'ils le réduisent.
- Les erreurs de saisie sont validées **par l'API** et affichées champ par champ, en français.

---

## Résultats

Modèle en service : **v3** (Random Forest, configuration C2, `max_depth = 8`, données D2),
évalué sur un jeu de test de 4 484 clients jamais vus pendant l'entraînement :

| Métrique | Validation | Test |
|---|---|---|
| AUC ROC | 0,786 | **0,782** |
| Gini | 0,573 | **0,563** |
| F1 macro | 0,695 | **0,684** |
| Rappel (défauts détectés) | 0,633 | **0,615** |
| Précision (défaut) | 0,486 | 0,468 |

| Indicateur de production | Valeur |
|---|---|
| Latence de prédiction (p95, lot de 1 000 clients) | ≈ 3 ms |
| Taille du modèle | 0,9 Mo |
| Répartition des décisions (test) | 45 % accord · 34 % étude manuelle · 21 % refus |

### Historique des versions

Chaque version est produite par le workflow de réentraînement et n'est promue que si elle
passe la [règle de promotion](#règle-de-promotion).

| Version | Données | Configuration | AUC test | Comparée à | Décision |
|---|---|---|---|---|---|
| v1 | D1 (20 000 clients) | C1 (profondeur 5) | 0,7647 | — | promue |
| v2 | D2 (30 000 clients) | C1 | 0,7743 | v1 : 0,7716 | promue |
| v3 | D2 | C2 (profondeur 8) | **0,7815** | v2 : 0,7743 | **promue, en service** |
| — | D2 | C3 (profondeur 2) | 0,7567 | v3 : 0,7815 | **refusée**, v3 reste en service |

### Comparaison de modèles

Comparaison par **validation croisée stratifiée en 5 plis**, le jeu de test restant intouché :

| Modèle | AUC | F1 macro | Latence | Taille |
|---|---|---|---|---|
| Gradient Boosting (HistGB) | 0,786 ± 0,005 | 0,686 | 1,5 ms | 0,12 Mo |
| Random Forest, profondeur 10 | 0,785 ± 0,006 | 0,695 | 5,1 ms | 2,06 Mo |
| **Random Forest, profondeur 5 (point de départ, C1)** | 0,781 ± 0,007 | 0,677 | 4,9 ms | 0,21 Mo |
| Arbre de décision | 0,767 ± 0,005 | 0,669 | 0,4 ms | 0,004 Mo |
| Régression logistique (référence scorecard) | 0,761 ± 0,005 | 0,675 | 0,6 ms | 0,002 Mo |

**Choix** : les trois premiers modèles sont à égalité statistique (écarts inférieurs à un
écart-type). Le Random Forest a été retenu pour sa légèreté, sa stabilité et parce que SHAP
l'explique de façon exacte. Sa profondeur sert ensuite de levier lors du réentraînement
(C1 → C2). La régression logistique, à seulement 0,02 d'AUC, montre pourquoi les scorecards
restent utilisées en banque : presque aussi performantes, et entièrement explicables.

![Comparaison des modèles](docs/figures/05_comparaison_modeles.png)

---

## Démarche data science

**Jeu de données** : 30 000 titulaires de carte de crédit (Taïwan, 2005), 23 variables,
22,1 % de défauts.

**Constats de l'analyse exploratoire** ([script](scripts/explore_data.py)) :

- Le **retard de paiement du dernier mois** est le signal le plus fort : le taux de défaut
  passe de 13 % (paiement à temps) à 34 % (1 mois de retard) puis 69 % (2 mois).
- Codes non documentés dans `EDUCATION` (345 lignes) et `MARRIAGE` (54 lignes).
- 35 profils dupliqués, 1 930 clients avec une facture négative (trop-perçu, conservés).
- Montants très asymétriques (médiane 22 000 NT$, maximum 1,6 M NT$).

| Taux de défaut selon le retard du dernier mois | Variables les plus corrélées au défaut |
|---|---|
| ![](docs/figures/02_taux_defaut_par_pay1.png) | ![](docs/figures/04_correlations_cible.png) |

**Décisions de prétraitement** ([`src/preprocessing.py`](src/preprocessing.py)) :

- Codes non documentés regroupés dans la catégorie « autre ».
- Doublons retirés **avant** le découpage, pour éviter une fuite entre entraînement et test.
- Variables construites : **pire retard** sur 6 mois, **nombre de mois en retard**,
  **taux d'utilisation** du plafond.
- Découpage 70 / 15 / 15 **par identifiant client** (empreinte SHA-256 de l'ID) : un client
  garde toujours la même affectation, même quand de nouvelles données arrivent. Les versions
  successives du modèle sont donc comparées sur un jeu de test cohérent.
- `class_weight="balanced"` face au déséquilibre des classes.
- **Le même code de prétraitement est utilisé à l'entraînement et par l'API**, pour éliminer
  tout écart entre les données d'entraînement et celles de production (*training-serving skew*).

---

## Architecture

![Architecture générale](docs/figures/architecture-generale.png)

La solution est répartie sur quatre zones :

- **Développement** : le poste du développeur, où le code est écrit et testé, où les nouvelles
  versions des données sont poussées avec DVC, et d'où Terraform crée l'infrastructure.
- **GitHub** : le dépôt (branches `feature/*`, `develop`, `main`) et trois workflows
  GitHub Actions : **CI**, **Réentraînement** et **CD**. Les images sont publiées sur GHCR.
- **Google Cloud** (projet `credit-risk-mlops-2627`, région `europe-west1`) : un bucket pour
  l'état Terraform, un bucket ML (données DVC, base et artefacts MLflow, modèles versionnés),
  la *Workload Identity Federation* qui donne à GitHub Actions un accès **sans clé**, et le
  cluster **GKE Autopilot**.
- **Cluster GKE** (namespace `credit-risk`) : le Deployment `credit-api` (2 pods), exposé par
  un Service LoadBalancer sur une IP publique, ainsi que Prometheus et Grafana.

Dans chaque pod, un seul conteneur sert l'interface React (construite dans l'image) et l'API
FastAPI. Au démarrage, l'application charge le modèle et ses métadonnées, vérifie que les
colonnes attendues correspondent au prétraitement actuel et crée l'explainer SHAP. Si le
modèle manque ou ne correspond pas, `/health` répond 503 et Kubernetes n'envoie pas de trafic
au pod.

**Stack technique**

| Domaine | Outils |
|---|---|
| Data / ML | pandas, scikit-learn, SHAP, matplotlib |
| API | FastAPI, Pydantic, Uvicorn |
| Interface | React 19, Vite, Tailwind CSS, Recharts |
| Tests | pytest, pytest-cov, httpx, Playwright |
| Qualité / CI | GitHub Actions, SonarQube Cloud (Quality Gate bloquant), branches protégées |
| Conteneur / registre | Docker multi-étapes, GitHub Container Registry |
| Infrastructure | Terraform (état dans GCS), Google Cloud, GKE Autopilot, Workload Identity Federation |
| Supervision | Prometheus, Grafana |
| MLOps | DVC (stockage GCS), MLflow (suivi des runs, registre de modèles) |

---

## Chaîne CI/CD

| Workflow | Déclenchement | Ce qu'il fait |
|---|---|---|
| [`ci.yml`](.github/workflows/ci.yml) | chaque pull request et chaque push sur `develop` / `main` | tests unitaires et d'intégration avec couverture, tests de bout en bout Playwright, analyse SonarQube Cloud avec Quality Gate bloquant |
| [`retrain.yml`](.github/workflows/retrain.yml) | push sur `main` qui modifie les données (`data/*.dvc`), la configuration (`configs/train.yaml`) ou le code du modèle | `dvc pull`, entraînement du candidat, suivi MLflow, règle de promotion, publication de la version promue |
| [`cd.yml`](.github/workflows/cd.yml) | réussite de la CI **ou** du Réentraînement sur `main` | contrôle préalable, image Docker avec le modèle `production`, smoke test du conteneur, publication sur GHCR, déploiement sur GKE, smoke test sur l'URL publique, **retour arrière automatique** en cas d'échec |

- **Branches protégées** : `develop` et `main` n'acceptent que des pull requests dont la CI est verte.
- **Aucun entraînement dans le CD** : l'image embarque toujours le modèle déjà promu
  (`models/production/` dans le bucket ML).
- **Images traçables** : chaque image est étiquetée `<commit>-v<N>` (ex. `3125f2d-v3`) ; le CD
  vérifie que les pods exécutent bien l'image livrée (comparaison du *digest*).
- **Pas de livraison inutile** : si le commit et la version du modèle sont déjà en service, le
  CD s'arrête au contrôle préalable. Un réentraînement refusé ne déclenche aucun déploiement.
- **Aucune clé stockée** : GitHub Actions s'authentifie auprès de Google Cloud par OIDC
  (*Workload Identity Federation*), avec un accès limité à ce dépôt.

Variables et secrets à définir dans le dépôt GitHub (*Settings → Secrets and variables → Actions*) :

| Nom | Type | Valeur |
|---|---|---|
| `GCP_PROJECT_ID` | variable | identifiant du projet Google Cloud |
| `GCP_WIF_PROVIDER` | variable | fournisseur Workload Identity (sortie Terraform) |
| `GCP_DEPLOYER_SA` | variable | compte de service `github-deployer` (sortie Terraform) |
| `GKE_CLUSTER` | variable | `credit-risk-cluster` |
| `GKE_REGION` | variable | `europe-west1` |
| `SONAR_TOKEN_MLOPS` | secret | jeton SonarQube Cloud |

---

## Réentraînement automatique (DVC + MLflow)

Les données sont versionnées par **DVC** : Git ne contient que la référence
`data/credit_default.csv.dvc` (empreinte et numéro de version), le fichier lui-même est stocké
dans `gs://credit-risk-mlops-2627-ml/dvc`. Les runs et les modèles sont suivis par **MLflow**
(base `mlflow/mlflow.db` et artefacts dans le même bucket, registre `credit-risk-model`,
alias `production`).

### Règle de promotion

Définie dans [`configs/promotion.yaml`](configs/promotion.yaml). Un candidat n'est promu que
s'il respecte **tous** les contrôles :

| Contrôle | Seuil |
|---|---|
| AUC ROC sur le test | ≥ 0,75 |
| F1 macro sur le test | ≥ 0,65 |
| Latence p95 d'une prédiction | ≤ 50 ms |
| AUC face à la version en service, **sur le même jeu de test** | baisse ≤ 0,005 |

Trois issues possibles :

- **promu** : nouvelle version `vN` enregistrée dans MLflow, alias `production` déplacé,
  modèle publié dans `models/vN/` et `models/production/`, puis le CD le déploie ;
- **refusé** : le run est conservé dans MLflow avec ses motifs, le workflow échoue, rien ne
  change en production ;
- **inchangé** : données, configuration et code identiques à la version en service (mêmes
  empreintes) : aucun entraînement inutile.

### Scénario A — nouvelles données

```bash
python scripts/download_data.py          # télécharge le jeu UCI dans data/raw/
python scripts/make_dataset.py D2        # écrit data/credit_default.csv, lance dvc add, note la version
dvc push                                 # envoie les données dans le bucket
git checkout -b data/d2
git add data/credit_default.csv.dvc
git commit -m "data: version D2 (30 000 clients)"
git push -u origin data/d2               # puis pull request vers develop, puis develop -> main
```

### Scénario B — nouvelle configuration

Modifier `configs/train.yaml` (par exemple `max_depth: 5` → `8`), puis la même suite de
pull requests. À la fusion sur `main`, le réentraînement démarre seul.

Une modification qui ne touche ni les données, ni la configuration, ni le code du modèle
(par exemple ce README) **ne déclenche pas** de réentraînement.

### Consulter MLflow

```bash
gcloud storage cp gs://credit-risk-mlops-2627-ml/mlflow/mlflow.db mlflow.db
mlflow ui --backend-store-uri sqlite:///mlflow.db
```

Ouvrir http://127.0.0.1:5000 : expérience des réentraînements, runs promus et refusés,
registre `credit-risk-model`.

---

## IA explicable (SHAP)

- `TreeExplainer` calcule les **valeurs de Shapley exactes** du Random Forest (pas
  d'approximation) ; un test vérifie l'additivité : score de référence + somme des
  contributions = probabilité prédite.
- **Explication locale** : `POST /explain` renvoie, pour un client, le score de référence du
  modèle et les 8 facteurs qui pèsent le plus, en points de pourcentage, avec leur valeur
  lisible (« 2 mois de retard », « 96 % »).
- **Explication globale** : [`scripts/shap_figures.py`](scripts/shap_figures.py) produit
  l'importance moyenne des variables et le graphique *beeswarm*.

| Importance globale | Effet de chaque variable selon sa valeur |
|---|---|
| ![](docs/figures/shap_importance.png) | ![](docs/figures/shap_beeswarm.png) |

```bash
python scripts/shap_figures.py           # écrit docs/figures/shap_importance.png et shap_beeswarm.png
```

---

## Supervision (Prometheus + Grafana)

L'API expose sur `/metrics` :

| Métrique | Contenu |
|---|---|
| `credit_api_requests_total` | requêtes par route, méthode et code HTTP |
| `credit_api_request_duration_seconds` | histogramme de latence par route |
| `credit_api_rejected_inputs_total` | entrées rejetées par la validation (422) |
| `credit_api_predictions_total` | prédictions servies, par décision |
| `credit_api_model_info` | version du modèle chargé |

Règles d'alerte ([`monitoring/prometheus/alert-rules.yml`](monitoring/prometheus/alert-rules.yml)) :

| Alerte | Condition |
|---|---|
| `EntreesRejeteesElevees` | au moins 5 entrées rejetées en 1 minute |
| `ApiInjoignable` | un pod ne répond plus à la collecte depuis 1 minute |
| `LatencePredictionElevee` | p95 de `/predict` au-dessus de 500 ms pendant 5 minutes |

Installation et accès :

```bash
# Mot de passe administrateur de Grafana : créé dans le cluster, jamais dans Git
kubectl create secret generic grafana-admin -n credit-risk --from-literal=password="<mot de passe>"
kubectl apply -k monitoring

kubectl port-forward service/prometheus -n credit-risk 9090:9090   # http://localhost:9090
kubectl port-forward service/grafana -n credit-risk 3000:3000      # http://localhost:3000 (admin)
```

Le tableau de bord « Risque Crédit - API en production » est versionné dans
`monitoring/grafana/dashboard.json` et chargé automatiquement.

---

## Démarrage rapide en local

### Prérequis

- Python 3.11
- Node.js 20 ou 22
- Docker (pour l'image)

### Installation

```bash
git clone https://github.com/CamaraNouha/credit-default-mlops.git
cd credit-default-mlops

python -m venv .venv
# Windows : .\.venv\Scripts\Activate.ps1   |   Linux / macOS : source .venv/bin/activate
pip install -r requirements-dev.txt -r requirements-ml.txt
```

### Données et entraînement

```bash
python scripts/download_data.py          # jeu UCI dans data/raw/credit_default.xls (empreinte vérifiée)
python scripts/make_dataset.py D2        # data/credit_default.csv (30 000 clients)
python -m src.train --config configs/train.yaml --data data/credit_default.csv
```

Le modèle et ses métadonnées sont écrits dans `models/`. Avec un accès au bucket, `dvc pull`
récupère directement la version des données référencée dans Git.

### Lancer l'application

```bash
# Interface compilée et servie par FastAPI
cd frontend && npm ci && npm run build && cd ..
uvicorn app.main:app --reload
```

Ouvrir http://127.0.0.1:8000 (interface) ou http://127.0.0.1:8000/docs (documentation de l'API).

### Construire et lancer l'image Docker

```bash
docker build -t credit-default-api:local .
docker run -d --name credit-api -p 8000:8000 credit-default-api:local
python scripts/smoke_test.py http://localhost:8000 local
```

L'image est construite en plusieurs étapes : Node.js compile l'interface, puis l'image
d'exécution (Python seul) embarque l'API et le modèle, tourne avec un utilisateur non root et
déclare un `HEALTHCHECK`.

---

## Tester

```bash
pytest tests/unit tests/integration --cov --cov-report=term-missing   # 127 tests
python -m playwright install chromium
pytest tests/e2e                                                      # 7 tests dans un vrai navigateur
```

- **127 tests unitaires et d'intégration** : prétraitement, découpage, métriques, règle de
  décision, règle de promotion, réentraînement, API, SHAP (dont l'additivité), et un test du
  pipeline complet *données → entraînement → artefacts → l'API sert le modèle produit*.
- **7 tests de bout en bout** Playwright sur l'interface.
- **98,6 % de couverture** sur le code Python.
- **Sécurité** : une vulnérabilité de type *path traversal* détectée par SonarQube sur les
  arguments du script d'entraînement a été corrigée (confinement des chemins + tests dédiés).
- **Garde-fou** : l'API refuse de servir un modèle dont les colonnes ne correspondent pas au
  prétraitement actuel.

---

## Créer l'infrastructure et déployer

Prérequis : `gcloud`, `terraform`, `kubectl` et `gke-gcloud-auth-plugin`
(`gcloud components install gke-gcloud-auth-plugin`).

```bash
gcloud auth login
gcloud auth application-default login
gcloud config set project credit-risk-mlops-2627

# Bucket de l'état Terraform (une seule fois, créé à la main)
gcloud storage buckets create gs://credit-risk-mlops-2627-tfstate --location=europe-west1

cd terraform
cp terraform.tfvars.example terraform.tfvars     # renseigner project_id (fichier ignoré par Git)
terraform init -backend-config="bucket=credit-risk-mlops-2627-tfstate"
terraform plan -out tfplan
terraform apply tfplan
terraform output                                 # valeurs à mettre dans les variables GitHub
cd ..

gcloud container clusters get-credentials credit-risk-cluster --region europe-west1 --project credit-risk-mlops-2627
```

Terraform crée le cluster GKE Autopilot, la *Workload Identity Federation*, le compte de
service `github-deployer` et ses droits, et le bucket ML.

**Le déploiement est ensuite automatique** : une fusion `develop` → `main` lance la CI, puis le
CD (image, GHCR, `kubectl apply -k k8s`, attente du déploiement, smoke test sur l'URL publique).

Vérifier l'état :

```bash
kubectl get pods,service -n credit-risk
curl http://35.195.144.76/health
curl http://35.195.144.76/model-card
```

---

## Revenir à la version précédente

**Automatique** : si le smoke test sur l'URL publique ou la vérification de l'image échoue, le
CD exécute lui-même `kubectl rollout undo` et la version précédente reste en service.

**Manuel** :

```bash
kubectl rollout history deployment/credit-api -n credit-risk
kubectl rollout undo deployment/credit-api -n credit-risk
kubectl rollout status deployment/credit-api -n credit-risk
```

Pour revenir à un **modèle** précédent, déplacer l'alias `production` sur la version voulue
dans le registre MLflow, ou rétablir l'ancienne configuration / l'ancienne référence DVC par
une pull request : la règle de promotion la compare alors à la version en service.

---

## Supprimer les ressources

Pour arrêter toute facturation après l'évaluation :

```bash
kubectl delete -k monitoring
kubectl delete namespace credit-risk        # supprime aussi le load balancer et son IP publique
cd terraform
terraform destroy                           # cluster, WIF, IAM, bucket ML et son contenu
cd ..
gcloud storage rm -r gs://credit-risk-mlops-2627-tfstate   # bucket d'état, créé à la main
```

Supprimer le namespace **avant** `terraform destroy` libère le load balancer créé par
Kubernetes, que Terraform ne connaît pas.

---

## API

| Méthode | Route | Rôle |
|---|---|---|
| `GET` | `/health` | État du service et version du modèle (503 si aucun modèle chargé) |
| `POST` | `/predict` | Probabilité de défaut, classe, décision et version du modèle |
| `POST` | `/explain` | Score de référence et 8 principaux facteurs SHAP de la décision |
| `GET` | `/model-card` | Fiche du modèle en service : version, données, commit, run MLflow, métriques |
| `GET` | `/portfolio` | Statistiques du portefeuille de test (tableau de bord) |
| `GET` | `/metrics` | Métriques Prometheus |
| `GET` | `/docs` | Documentation interactive (Swagger) |

**Exemple** :

```bash
curl -X POST http://35.195.144.76/predict \
  -H "Content-Type: application/json" \
  -d @examples/client_risque.json
```

```json
{
  "model_version": "v3",
  "probabilite_defaut": 0.862,
  "prediction": 1,
  "libelle": "Défaut probable",
  "decision": "REFUS",
  "seuils": { "accord_si_inferieur_a": 0.35, "refus_si_superieur_ou_egal_a": 0.6 }
}
```

Une entrée invalide renvoie une **erreur 422** qui nomme chaque champ en cause :

```json
{
  "erreur": "Entrée invalide",
  "details": [
    { "champ": "AGE", "message": "Doit être supérieur ou égal à 18", "valeur_recue": 10 }
  ],
  "aide": "Corrigez les champs listés puis renvoyez la requête. Le format attendu est décrit sur /docs."
}
```

Sous Windows PowerShell, utiliser `curl.exe` et `--data-binary "@examples/client_risque.json"`.

---

## Structure du dépôt

```
├── app/                  API FastAPI (routes, schémas, chargement du modèle, métriques, SHAP)
├── frontend/             Interface React (Vite + Tailwind), construite dans app/static
├── src/                  Données, prétraitement, entraînement, réentraînement, règle de promotion
├── configs/              train.yaml (configuration active), promotion.yaml (règle de promotion)
├── data/                 credit_default.csv.dvc (référence DVC des données)
├── scripts/              Téléchargement, versions D1/D2, analyse, comparaison, figures SHAP, smoke test
├── tests/                unit/, integration/, e2e/
├── examples/             Requêtes d'exemple (client fiable, à risque, invalide)
├── k8s/                  Namespace, Deployment, Service, ConfigMap, Kustomize
├── monitoring/           Prometheus, règles d'alerte, Grafana et tableau de bord
├── terraform/            GKE Autopilot, Workload Identity Federation, IAM, bucket ML
├── docs/                 Figures et captures
├── Dockerfile            Image multi-étapes
└── .github/workflows/    ci.yml, cd.yml, retrain.yml
```

---

## Limites

- Données de 2005 issues d'une seule banque taïwanaise : le modèle n'est pas transposable
  tel quel à une autre population sans réentraînement.
- Le codage des statuts de paiement présente des incohérences connues entre les mois.
- Les seuils de décision (35 % / 60 %) sont illustratifs : en banque, ils seraient fixés à
  partir du coût réel d'un défaut et d'un refus à tort.
- `class_weight="balanced"` déplace les probabilités vers le haut : un calibrage
  (`CalibratedClassifierCV`) serait nécessaire pour lire la PD comme une probabilité réelle.
- La variable sexe est retirée, mais l'âge et la situation familiale restent utilisés :
  une analyse d'équité plus poussée serait nécessaire avant tout usage réel.
- L'application est exposée en HTTP, sans authentification : un usage réel demanderait HTTPS,
  un contrôle d'accès et un journal des décisions.
- La base MLflow est un fichier SQLite dans le bucket : les réentraînements sont donc
  exécutés un par un (`concurrency` dans le workflow) ; un serveur MLflow serait préférable
  pour une équipe.

---

## Données et crédits

Jeu de données : I-Cheng Yeh, *Default of Credit Card Clients*, UCI Machine Learning Repository
(2009), licence CC BY 4.0.
Référence : Yeh, I. C., & Lien, C. H. (2009). *The comparisons of data mining techniques for the
predictive accuracy of probability of default of credit card clients.* Expert Systems with
Applications, 36(2), 2473–2480.

**Auteur** : Camara Nouha — élève ingénieur en Intelligence Artificielle, ENIAD Berkane.
Recherche un stage de fin d'études (PFE) de 6 mois à partir de février 2027, en data et IA
appliquées à la finance.
[LinkedIn](https://www.linkedin.com/in/TON-PROFIL) · [GitHub](https://github.com/CamaraNouha)
