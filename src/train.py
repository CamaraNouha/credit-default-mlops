"""Entraînement du modèle de risque de défaut.

Usage (depuis la racine du projet) :
    python -m src.train --config configs/train.yaml --data data/credit_default.csv

En production, l'entraînement est lancé par src.retrain (réentraînement automatique),
qui ajoute le suivi MLflow et la règle de promotion.
"""

import argparse
import hashlib
import json
import os
import platform
import subprocess
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
import yaml

from src.data import RAW_PATH, load_raw
from src.evaluate import compute_metrics, confusion, measure_inference
from src.models import build_model, for_serving
from src.paths import safe_path
from src.portfolio import build_portfolio
from src.preprocessing import FEATURE_COLUMNS, prepare_training_data


@dataclass
class TrainingResult:
    model: object
    metadata: dict
    X_test: pd.DataFrame
    y_test: pd.Series


def load_config(path: Path) -> dict:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def file_sha256(path: Path) -> str:
    """Empreinte du fichier de données : prouve sur quelles données le modèle a été entraîné."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def git_commit() -> str:
    """Commit complet (variable GIT_COMMIT en CI, sinon git local)."""
    if os.environ.get("GIT_COMMIT"):
        return os.environ["GIT_COMMIT"]
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True, stderr=subprocess.DEVNULL
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def split_by_id(ids: pd.Series, test_size: float, val_size: float) -> pd.Series:
    """Affecte chaque client à train / val / test d'après une empreinte de son ID.

    Le découpage ne dépend que de l'ID : un client garde la même affectation dans
    toutes les versions des données (D1, D2...). Les clients de test de D1 restent
    donc en test dans D2, et aucun modèle n'a jamais été entraîné sur un client
    de test : la comparaison avec la version en production reste honnête.
    """
    def position(value) -> float:
        digest = hashlib.sha256(str(value).encode("utf-8")).hexdigest()
        return int(digest[:8], 16) / 0x100000000  # nombre stable entre 0 et 1

    u = ids.map(position)
    return pd.Series(
        np.select([u < test_size, u < test_size + val_size], ["test", "val"], default="train"),
        index=ids.index,
    )


def zone_shares(proba, approve_below: float, refuse_from: float) -> dict:
    """Part des clients dans chaque zone de décision."""
    n = len(proba)
    accord = int((proba < approve_below).sum())
    refus = int((proba >= refuse_from).sum())
    return {
        "accord": round(accord / n, 3),
        "etude_manuelle": round((n - accord - refus) / n, 3),
        "refus": round(refus / n, 3),
    }


def train(cfg: dict, data_path: Path, model_version: str, dataset_version: str) -> TrainingResult:
    """Entraîne et évalue un modèle, sans rien écrire sur le disque."""
    # 1. Données
    df = load_raw(data_path, keep_id=True)
    ids = df.pop("ID") if "ID" in df.columns else pd.Series(range(len(df)), index=df.index)
    X, y = prepare_training_data(df)
    split = split_by_id(ids.loc[X.index], cfg["split"]["test_size"], cfg["split"]["val_size"])
    X_train, y_train = X[split == "train"], y[split == "train"]
    X_val, y_val = X[split == "val"], y[split == "val"]
    X_test, y_test = X[split == "test"], y[split == "test"]

    # 2. Entraînement
    model = build_model(cfg["model"]["architecture"], cfg["model"]["params"], cfg["seed"])
    start = time.perf_counter()
    model.fit(X_train, y_train)
    training_seconds = round(time.perf_counter() - start, 2)

    # En service, une requête = un client : le parallélisme coûterait plus qu'il ne rapporte.
    for_serving(model)

    # 3. Évaluation
    decision = cfg["decision"]
    threshold = decision["threshold"]
    val_proba = model.predict_proba(X_val)[:, 1]
    test_proba = model.predict_proba(X_test)[:, 1]

    metadata = {
        "model_version": model_version,
        "architecture": cfg["model"]["architecture"],
        "config": cfg["name"],
        "params": cfg["model"]["params"],
        "dataset_version": dataset_version,
        "dataset_sha256": file_sha256(data_path),
        "dvc_hash": None,       # rempli par src.retrain
        "git_commit": git_commit(),
        "mlflow_run_id": None,  # rempli par src.retrain
        "trained_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "features": FEATURE_COLUMNS,
        "decision": decision,
        "metrics": {
            "validation": compute_metrics(y_val, val_proba, threshold),
            "test": compute_metrics(y_test, test_proba, threshold),
        },
        "confusion_test": confusion(y_test, test_proba, threshold),
        "zones_test": zone_shares(test_proba, decision["approve_below"], decision["refuse_from"]),
        "portfolio": build_portfolio(X_test, y_test, test_proba, decision),
        "data": {
            "n_total": len(X),
            "n_train": len(X_train),
            "n_val": len(X_val),
            "n_test": len(X_test),
            "taux_defaut": round(float(y.mean()), 4),
        },
        "training_seconds": training_seconds,
        "inference": measure_inference(model, X_test.head(1000)),
        "sklearn_version": sklearn.__version__,
        "python_version": platform.python_version(),
    }
    return TrainingResult(model=model, metadata=metadata, X_test=X_test, y_test=y_test)


def save(result: TrainingResult, out_dir: Path) -> None:
    """Écrit model.joblib et metadata.json (le chargement par l'API se fait depuis ce dossier)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    model_path = out_dir / "model.joblib"
    joblib.dump(result.model, model_path, compress=3)
    result.metadata["model_size_mb"] = round(model_path.stat().st_size / 1e6, 3)
    with open(out_dir / "metadata.json", "w", encoding="utf-8") as f:
        json.dump(result.metadata, f, indent=2, ensure_ascii=False)


def main(argv=None) -> dict:
    parser = argparse.ArgumentParser(description="Entraîne le modèle de risque de défaut.")
    parser.add_argument("--config", required=True, help="Fichier YAML de configuration")
    parser.add_argument("--data", default=str(RAW_PATH), help="Fichier de données (.xls ou .csv)")
    parser.add_argument("--model-version", default="local")
    parser.add_argument("--dataset-version", default="D1")
    parser.add_argument("--output-dir", default="models")
    args = parser.parse_args(argv)

    # Tous les chemins reçus en argument sont validés avant usage.
    config_path = safe_path(args.config)
    data_path = safe_path(args.data)
    out_dir = safe_path(args.output_dir)

    result = train(load_config(config_path), data_path, args.model_version, args.dataset_version)
    save(result, out_dir)

    print(json.dumps(result.metadata, indent=2, ensure_ascii=False))
    return result.metadata


if __name__ == "__main__":
    main()