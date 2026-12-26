# Risque Crédit — Scoring de défaut de paiement avec une chaîne MLOps complète

[![CI](https://github.com/CamaraNouha/credit-default-mlops/actions/workflows/ci.yml/badge.svg)](https://github.com/CamaraNouha/credit-default-mlops/actions/workflows/ci.yml)
[![Quality Gate](https://sonarcloud.io/api/project_badges/measure?project=CamaraNouha_credit-default-mlops&metric=alert_status)](https://sonarcloud.io/summary/new_code?id=CamaraNouha_credit-default-mlops)
[![Coverage](https://sonarcloud.io/api/project_badges/measure?project=CamaraNouha_credit-default-mlops&metric=coverage)](https://sonarcloud.io/summary/new_code?id=CamaraNouha_credit-default-mlops)
![Python](https://img.shields.io/badge/Python-3.11-blue)
![scikit--learn](https://img.shields.io/badge/scikit--learn-1.9-orange)
![FastAPI](https://img.shields.io/badge/FastAPI-0.168-009688)
![React](https://img.shields.io/badge/React-19-61DAFB)

Application web d'aide à la décision pour **analystes crédit** : à partir du profil d'un client
et de son historique de paiement sur 6 mois, un modèle de machine learning estime sa
**probabilité de défaut (PD)** et la traduit en décision métier : **accord, étude manuelle ou refus**.

Le projet couvre toute la chaîne, de l'analyse des données jusqu'à la mise en production :
exploration, comparaison de modèles, API, interface web, tests automatisés, intégration continue
avec Quality Gate, puis conteneurisation, déploiement Kubernetes et réentraînement automatique
(voir la [feuille de route](#feuille-de-route)).

> Mini-projet du module DevOps & MLOps — cycle ingénieur en Intelligence Artificielle, ENIAD Berkane.

---

## Sommaire

- [Contexte métier](#contexte-métier)
- [Aperçu](#aperçu)
- [Résultats](#résultats)
- [Démarche data science](#démarche-data-science)
- [Architecture](#architecture)
- [Qualité logicielle et MLOps](#qualité-logicielle-et-mlops)
- [Démarrage rapide](#démarrage-rapide)
- [API](#api)
- [Structure du dépôt](#structure-du-dépôt)
- [Feuille de route](#feuille-de-route)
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
| Gouvernance | Fiche modèle, traçabilité, validation | Route `/model-card` : version, données, commit Git, métriques |
| Équité | Variables discriminatoires interdites | La variable **sexe est retirée** du modèle |

**Utilisateur cible** : un analyste crédit qui saisit le dossier d'un client et obtient en
quelques millisecondes un score, une décision et la version du modèle qui l'a produite.

---

## Aperçu

| Analyse d'un client | Entrée invalide → erreur explicite | Modèle en service |
|---|---|---|
| ![Analyse](docs/screenshots/analyse-accord.png) | ![Erreur 422](docs/screenshots/erreur-422.png) | ![Fiche modèle](docs/screenshots/modele-en-service.png) |

- Formulaire en 3 étapes, avec exemples préremplis (« client fiable », « client à risque »).
- Jauge de risque dont les zones suivent les seuils renvoyés par l'API.
- Les erreurs de saisie sont validées **par l'API** et affichées champ par champ, en français.

---

## Résultats

Modèle en service (**v1**, Random Forest, configuration C1), évalué sur un jeu de test de
4 495 clients jamais vus pendant l'entraînement :

| Métrique | Validation | Test |
|---|---|---|
| AUC ROC | 0,777 | **0,767** |
| Gini | 0,554 | **0,533** |
| F1 macro | 0,673 | **0,676** |
| Rappel (défauts détectés) | 0,652 | **0,640** |
| Précision (défaut) | 0,441 | 0,446 |

| Indicateur de production | Valeur |
|---|---|
| Latence d'une prédiction (p50 / p95) | ≈ 5 ms / 10 ms |
| Taille du modèle | 0,2 Mo |
| Répartition des décisions (test) | 48 % accord · 31 % étude manuelle · 21 % refus |

### Comparaison de modèles

Comparaison par **validation croisée stratifiée en 5 plis**, le jeu de test restant intouché :

| Modèle | AUC | F1 macro | Latence | Taille |
|---|---|---|---|---|
| Gradient Boosting (HistGB) | 0,786 ± 0,005 | 0,686 | 1,5 ms | 0,12 Mo |
| Random Forest, profondeur 10 | 0,785 ± 0,006 | 0,695 | 5,1 ms | 2,06 Mo |
| **Random Forest, profondeur 5 (retenu)** | 0,781 ± 0,007 | 0,677 | 4,9 ms | 0,21 Mo |
| Arbre de décision | 0,767 ± 0,005 | 0,669 | 0,4 ms | 0,004 Mo |
| Régression logistique (référence scorecard) | 0,761 ± 0,005 | 0,675 | 0,6 ms | 0,002 Mo |

**Choix** : les trois premiers modèles sont à égalité statistique (écarts inférieurs à un écart-type).
Le Random Forest de profondeur 5 a été retenu pour sa légèreté et sa stabilité ; la profondeur
servira de levier lors du réentraînement. La régression logistique, à seulement 0,02 d'AUC,
montre pourquoi les scorecards restent utilisées en banque : presque aussi performantes,
et entièrement explicables.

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
- Découpage stratifié 70 / 15 / 15 et `class_weight="balanced"` face au déséquilibre des classes.
- **Le même code de prétraitement est utilisé à l'entraînement et par l'API**, pour éliminer
  tout écart entre les données d'entraînement et celles de production (*training-serving skew*).

---

## Architecture

```mermaid
flowchart LR
    U[Analyste crédit<br/>navigateur] -->|page React| A
    U -->|POST /predict| A
    subgraph A[Application FastAPI]
        V[Validation Pydantic<br/>erreurs 422 explicites] --> P[Prétraitement partagé]
        P --> M[Modèle scikit-learn<br/>+ metadata.json]
        M --> D[Règle de décision<br/>3 zones]
    end
    D -->|PD, décision,<br/>version du modèle| U
```

```mermaid
flowchart LR
    G[Branche feature] -->|pull request| CI
    subgraph CI[GitHub Actions]
        T1[Tests unitaires] --> T2[Tests d'intégration<br/>API + modèle] --> Q[SonarQube Cloud<br/>Quality Gate]
    end
    CI -->|vert : fusion autorisée| DEV[develop]
    CI -.->|rouge : fusion bloquée| X[PR refusée]
    DEV -->|PR| MAIN[main]
    MAIN -.->|à venir| CD[Image Docker → registre → Kubernetes]
```

**Stack technique**

| Domaine | Outils |
|---|---|
| Data / ML | pandas, scikit-learn, matplotlib |
| API | FastAPI, Pydantic, Uvicorn |
| Interface | React 19, Vite, Tailwind CSS, Recharts |
| Tests | pytest, pytest-cov, Playwright |
| Qualité / CI | GitHub Actions, SonarQube Cloud, règles de protection de branches |
| Prévu | Docker, Kubernetes (k3s), Terraform (AWS), DVC, MLflow, Prometheus, Grafana |

---

## Qualité logicielle et MLOps

- **71 tests automatisés** : prétraitement, métriques, règle de décision, API, et un test
  du pipeline complet *données → entraînement → artefacts → l'API sert le modèle produit*.
- **98 % de couverture** sur le code Python.
- **Intégration continue** à chaque pull request ; **SonarQube Cloud** avec Quality Gate bloquant.
- **Branches protégées** : `develop` et `main` n'acceptent que des pull requests dont la CI est verte.
- **Sécurité** : une vulnérabilité de type *path traversal* détectée par SonarQube sur les
  arguments du script d'entraînement a été corrigée (confinement des chemins + tests dédiés).
- **Traçabilité** : chaque modèle est livré avec ses métadonnées (version, configuration,
  empreinte SHA-256 des données, commit Git, métriques), exposées par `/model-card`.
- **Garde-fou** : l'API refuse de démarrer si les colonnes attendues par le modèle ne
  correspondent pas au prétraitement actuel.

---

## Démarrage rapide

### Prérequis

- Python 3.11
- Node.js 20 ou 22
- Le jeu de données UCI (non versionné dans Git)

### Installation

```bash
git clone https://github.com/CamaraNouha/credit-default-mlops.git
cd credit-default-mlops

python -m venv .venv
# Windows : .\.venv\Scripts\Activate.ps1   |   Linux / macOS : source .venv/bin/activate
pip install -r requirements-dev.txt
```

### Données et entraînement

1. Télécharger le jeu de données sur
   [UCI — Default of Credit Card Clients](https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients).
2. Placer le fichier dans `data/raw/credit_default.xls`.
3. Entraîner le modèle (≈ 1 seconde) :

```bash
python -m src.train --config configs/train_c1.yaml
```

Le modèle et ses métadonnées sont écrits dans `models/`.

### Lancer l'application

```bash
# Interface compilée et servie par FastAPI
cd frontend && npm install && npm run build && cd ..
uvicorn app.main:app --reload
```

Ouvrir http://127.0.0.1:8000 (interface) ou http://127.0.0.1:8000/docs (documentation de l'API).

### Lancer les tests

```bash
pytest tests/unit tests/integration --cov --cov-report=term-missing
```

---

## API

| Méthode | Route | Rôle |
|---|---|---|
| `GET` | `/health` | État du service et version du modèle (503 si aucun modèle chargé) |
| `POST` | `/predict` | Probabilité de défaut, classe, décision et version du modèle |
| `GET` | `/model-card` | Fiche du modèle en service, générée depuis ses métadonnées |
| `GET` | `/docs` | Documentation interactive (Swagger) |

**Exemple** :

```bash
curl -X POST http://127.0.0.1:8000/predict \
  -H "Content-Type: application/json" \
  -d @examples/client_risque.json
```

```json
{
  "model_version": "v1",
  "probabilite_defaut": 0.853,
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

---

## Structure du dépôt

```
├── app/                  API FastAPI (routes, schémas, chargement du modèle, décision)
├── frontend/             Interface React (Vite + Tailwind)
├── src/                  Code ML : chargement, prétraitement, entraînement, évaluation
├── configs/              Configurations d'entraînement versionnées
├── scripts/              Analyse exploratoire, comparaison de modèles
├── tests/                Tests unitaires, d'intégration et de bout en bout
├── examples/             Requêtes d'exemple (client fiable, à risque, invalide)
├── docs/                 Figures et captures
└── .github/workflows/    Intégration continue
```

---

## Feuille de route

- [x] Analyse exploratoire et décisions de prétraitement
- [x] Comparaison de 5 algorithmes par validation croisée
- [x] API FastAPI avec validation explicite et fiche modèle
- [x] Interface React pour analystes crédit
- [x] Tests unitaires et d'intégration, CI GitHub Actions, Quality Gate SonarQube
- [ ] Test de bout en bout Playwright dans la CI *(en cours)*
- [ ] Image Docker multi-étapes et livraison continue vers un registre
- [ ] Infrastructure AWS avec Terraform, déploiement Kubernetes (k3s), retour arrière
- [ ] Versionnement des données (DVC) et des expériences (MLflow), réentraînement automatique
- [ ] Monitoring Prometheus / Grafana avec alertes
- [ ] IA explicable (SHAP) : facteurs de risque de chaque décision
- [ ] Assistant IA pour l'analyste, appuyé sur des outils (prédiction, explication, simulation)

---

## Limites

- Données de 2005 issues d'une seule banque taïwanaise : le modèle n'est pas transposable
  tel quel à une autre population sans réentraînement.
- Le codage des statuts de paiement présente des incohérences connues entre les mois.
- Les seuils de décision (35 % / 60 %) sont illustratifs : en banque, ils seraient fixés à
  partir du coût réel d'un défaut et d'un refus à tort.
- La variable sexe est retirée, mais l'âge et la situation familiale restent utilisés :
  une analyse d'équité plus poussée serait nécessaire avant tout usage réel.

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
[LinkedIn](https://www.linkedin.com/in/nouha-camara-1aa150285/) · [GitHub](https://github.com/CamaraNouha)