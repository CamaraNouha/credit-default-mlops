"""Réentraînement automatique : entraîne un candidat, le compare à la version en service
et ne l'enregistre (MLflow Model Registry) que s'il passe la règle de promotion.

Usage (en CI, après `dvc pull`) :
    python -m src.retrain

Résultat :
    - promu    : nouvelle version vN enregistrée, alias « production », models/ prêt à livrer
    - refusé   : run conservé dans MLflow avec ses motifs, code de sortie 1, rien ne change
    - inchangé : données, configuration et code identiques à la version en service
"""

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

import mlflow
import mlflow.sklearn
import yaml
from mlflow.exceptions import MlflowException
from mlflow.tracking import MlflowClient
from sklearn.metrics import roc_auc_score

from src.paths import safe_path
from src.promotion import Decision, decide, load_rules
from src.train import load_config, save, train

EXPERIMENT_NAME = "credit-risk"
MODEL_NAME = "credit-risk-model"
PRODUCTION_ALIAS = "production"
ROOT = Path(__file__).resolve().parents[1]
# « Code de l'architecture » : un changement dans ces fichiers déclenche un réentraînement.
CODE_FILES = ["src/models.py", "src/preprocessing.py", "src/train.py"]
# MLflow enregistre les modèles au format skops (plus sûr que pickle) : on autorise
# uniquement les structures d'arbres de scikit-learn, produites par notre propre entraînement.
SKOPS_TRUSTED_TYPES = [
    "sklearn.tree._tree.Tree",
    "sklearn.ensemble._hist_gradient_boosting.predictor.TreePredictor",
]


def read_dvc_file(path: Path) -> tuple[str, str]:
    """Renvoie (hash DVC, version des données) à partir du fichier .dvc suivi par Git."""
    with open(path, encoding="utf-8") as f:
        content = yaml.safe_load(f)
    dvc_hash = content["outs"][0]["md5"]
    version = (content.get("meta") or {}).get("version")
    if not version:
        raise ValueError(f"{path} : ajoutez « meta: version: Dn » (voir scripts/make_dataset.py)")
    return dvc_hash, version


def code_hash(root: Path = ROOT) -> str:
    """Empreinte du code de l'architecture (fins de ligne normalisées Windows/Linux)."""
    h = hashlib.sha256()
    for name in CODE_FILES:
        h.update((root / name).read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()


def config_hash(cfg: dict) -> str:
    return hashlib.sha256(json.dumps(cfg, sort_keys=True).encode("utf-8")).hexdigest()


def flat_params(cfg: dict) -> dict:
    params = {"config": cfg["name"], "architecture": cfg["model"]["architecture"], "seed": cfg["seed"]}
    params.update({f"model.{k}": v for k, v in (cfg["model"]["params"] or {}).items()})
    params.update({f"decision.{k}": v for k, v in cfg["decision"].items()})
    return params


def get_experiment_id(client: MlflowClient) -> str:
    experiment = client.get_experiment_by_name(EXPERIMENT_NAME)
    if experiment is not None:
        return experiment.experiment_id
    # En CI, les artefacts (modèles) vont dans le bucket GCS ; en local, dans ./mlruns.
    return client.create_experiment(EXPERIMENT_NAME, artifact_location=os.environ.get("MLFLOW_ARTIFACT_ROOT"))


def get_champion(client: MlflowClient):
    """Version actuellement en service (alias « production »), ou None."""
    try:
        return client.get_model_version_by_alias(MODEL_NAME, PRODUCTION_ALIAS)
    except MlflowException:
        return None


def write_outputs(outputs: dict) -> None:
    """Sorties lisibles par les étapes suivantes du workflow GitHub Actions."""
    path = os.environ.get("GITHUB_OUTPUT")
    if path:
        with open(path, "a", encoding="utf-8") as f:
            for key, value in outputs.items():
                f.write(f"{key}={value}\n")


def write_summary(title: str, decision: Decision | None, extra: dict) -> None:
    lines = [f"## {title}", "", "| Élément | Valeur |", "|---|---|"]
    lines += [f"| {k} | `{v}` |" for k, v in extra.items()]
    if decision is not None:
        lines += ["", "| Contrôle | Résultat | Détail |", "|---|---|---|"]
        lines += [f"| {c.name} | {'OK' if c.passed else 'REFUS'} | {c.detail} |" for c in decision.checks]
    text = "\n".join(lines) + "\n"
    print(text)
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if path:
        with open(path, "a", encoding="utf-8") as f:
            f.write(text)


def run(config_path: Path, rules_path: Path, data_path: Path, dvc_path: Path, out_dir: Path) -> str:
    """Exécute le réentraînement et renvoie « promoted », « refused » ou « unchanged »."""
    cfg = load_config(config_path)
    rules = load_rules(rules_path)
    dvc_hash, dataset_version = read_dvc_file(dvc_path)
    fingerprint = {"dvc_hash": dvc_hash, "config_hash": config_hash(cfg), "code_hash": code_hash()}

    client = MlflowClient()
    experiment_id = get_experiment_id(client)
    champion = get_champion(client)

    # Rien n'a changé par rapport à la version en service : pas de nouvelle version.
    if champion is not None:
        champion_tags = client.get_run(champion.run_id).data.tags
        if all(champion_tags.get(k) == v for k, v in fingerprint.items()):
            write_outputs({"status": "unchanged", "model_version": f"v{champion.version}"})
            write_summary("Réentraînement inutile : identique à la version en service", None,
                          {"Version en service": f"v{champion.version}"})
            return "unchanged"

    result = train(cfg, data_path, model_version="candidat", dataset_version=dataset_version)
    test_metrics = result.metadata["metrics"]["test"]

    run_name = f"{cfg['name']}-{dataset_version}"
    with mlflow.start_run(experiment_id=experiment_id, run_name=run_name) as active:
        run_id = active.info.run_id
        mlflow.set_tags({**fingerprint, "dataset_version": dataset_version,
                         "git_commit": result.metadata["git_commit"]})
        mlflow.log_params(flat_params(cfg))
        for split_name, metrics in result.metadata["metrics"].items():
            mlflow.log_metrics({f"{split_name}_{k}": v for k, v in metrics.items()})
        mlflow.log_metrics({
            "latence_ms_p95": result.metadata["inference"]["latence_ms_p95"],
            "training_seconds": result.metadata["training_seconds"],
            "n_train": result.metadata["data"]["n_train"],
        })
        model_info = mlflow.sklearn.log_model(
            result.model, name="model", input_example=result.X_test.head(3).astype("float64"),
            skops_trusted_types=SKOPS_TRUSTED_TYPES,
        )

        # Comparaison honnête : la version en service est évaluée sur le MÊME jeu de test.
        champion_auc = None
        if champion is not None:
            champion_model = mlflow.sklearn.load_model(f"models:/{MODEL_NAME}@{PRODUCTION_ALIAS}")
            champion_auc = round(float(roc_auc_score(
                result.y_test, champion_model.predict_proba(result.X_test)[:, 1])), 4)
            mlflow.log_metric("production_roc_auc_meme_test", champion_auc)

        candidate = {**test_metrics, "latence_ms_p95": result.metadata["inference"]["latence_ms_p95"]}
        decision = decide(candidate, champion_auc, rules)
        mlflow.log_dict({"promoted": decision.promoted, "checks": [c.__dict__ for c in decision.checks]},
                        "promotion.json")
        mlflow.set_tag("promotion", "acceptee" if decision.promoted else "refusee")
        production = f"v{champion.version}" if champion is not None else "aucune"

        if not decision.promoted:
            mlflow.set_tag("motifs_refus", " ; ".join(decision.reasons))
            write_outputs({"status": "refused", "model_version": production})
            write_summary(f"Candidat {run_name} REFUSÉ : {production} reste en service", decision,
                          {"Run MLflow": run_id, "Version en service": production})
            return "refused"

        registered = mlflow.register_model(model_info.model_uri, MODEL_NAME)
        version = f"v{registered.version}"
        client.set_registered_model_alias(MODEL_NAME, PRODUCTION_ALIAS, registered.version)
        client.set_model_version_tag(MODEL_NAME, registered.version, "dataset_version", dataset_version)
        client.set_model_version_tag(MODEL_NAME, registered.version, "config", cfg["name"])

        result.metadata.update({
            "model_version": version,
            "dvc_hash": dvc_hash,
            "code_hash": fingerprint["code_hash"],
            "mlflow_run_id": run_id,
            "mlflow_model": f"{MODEL_NAME}/{registered.version}",
            "promotion": {"checks": [c.__dict__ for c in decision.checks],
                          "previous_version": production},
        })
        save(result, out_dir)
        mlflow.log_artifact(str(out_dir / "metadata.json"))

    write_outputs({"status": "promoted", "model_version": version})
    write_summary(f"Candidat {run_name} PROMU : {version} remplace {production}", decision,
                  {"Version enregistrée": f"{MODEL_NAME} {version}", "Run MLflow": run_id,
                   "Hash DVC": dvc_hash, "Commit": result.metadata["git_commit"]})
    return "promoted"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Réentraînement automatique avec règle de promotion.")
    parser.add_argument("--config", default="configs/train.yaml")
    parser.add_argument("--rules", default="configs/promotion.yaml")
    parser.add_argument("--data", default="data/credit_default.csv")
    parser.add_argument("--dvc-file", default="data/credit_default.csv.dvc")
    parser.add_argument("--output-dir", default="models")
    args = parser.parse_args(argv)

    status = run(safe_path(args.config), safe_path(args.rules), safe_path(args.data),
                 safe_path(args.dvc_file), safe_path(args.output_dir))
    return 1 if status == "refused" else 0


if __name__ == "__main__":
    sys.exit(main())