"""Entraînement du modèle de risque de défaut.

Usage (depuis la racine du projet) :
    python -m src.train --config configs/train_c1.yaml
"""

import argparse
import hashlib
import json
import os
import platform
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

import joblib
import sklearn
import yaml
from sklearn.model_selection import train_test_split

from src.data import RAW_PATH, load_raw
from src.evaluate import compute_metrics, confusion, measure_inference
from src.models import build_model, for_serving
from src.paths import safe_path
from src.portfolio import build_portfolio
from src.preprocessing import FEATURE_COLUMNS, prepare_training_data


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
    """Commit courant (variable GIT_COMMIT en CI, sinon git local)."""
    if os.environ.get("GIT_COMMIT"):
        return os.environ["GIT_COMMIT"]
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], text=True, stderr=subprocess.DEVNULL
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def split_data(X, y, test_size: float, val_size: float, seed: int):
    """Découpage stratifié train / validation / test."""
    X_tmp, X_test, y_tmp, y_test = train_test_split(
        X, y, test_size=test_size, stratify=y, random_state=seed
    )
    val_ratio = val_size / (1 - test_size)
    X_train, X_val, y_train, y_val = train_test_split(
        X_tmp, y_tmp, test_size=val_ratio, stratify=y_tmp, random_state=seed
    )
    return X_train, X_val, X_test, y_train, y_val, y_test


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


def main(argv=None) -> dict:
    parser = argparse.ArgumentParser(description="Entraîne le modèle de risque de défaut.")
    parser.add_argument("--config", required=True, help="Fichier YAML de configuration")
    parser.add_argument("--data", default=str(RAW_PATH), help="Fichier de données (.xls ou .csv)")
    parser.add_argument("--model-version", default="v1")
    parser.add_argument("--dataset-version", default="D1")
    parser.add_argument("--output-dir", default="models")
    args = parser.parse_args(argv)

    # Tous les chemins reçus en argument sont validés avant usage.
    config_path = safe_path(args.config)
    data_path = safe_path(args.data)
    out_dir = safe_path(args.output_dir)

    cfg = load_config(config_path)

    # 1. Données
    df = load_raw(data_path)
    X, y = prepare_training_data(df)
    X_train, X_val, X_test, y_train, y_val, y_test = split_data(
        X, y, cfg["split"]["test_size"], cfg["split"]["val_size"], cfg["seed"]
    )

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
    inference = measure_inference(model, X_test.head(1000))

    # 4. Sauvegarde du modèle et de ses métadonnées (out_dir est déjà validé)
    out_dir.mkdir(parents=True, exist_ok=True)
    model_path = out_dir / "model.joblib"
    joblib.dump(model, model_path, compress=3)

    metadata = {
        "model_version": args.model_version,
        "architecture": cfg["model"]["architecture"],
        "config": cfg["name"],
        "params": cfg["model"]["params"],
        "dataset_version": args.dataset_version,
        "dataset_sha256": file_sha256(data_path),
        "git_commit": git_commit(),
        "mlflow_run_id": None,  # rempli plus tard (bonus MLflow)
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
        "inference": inference,
        "model_size_mb": round(model_path.stat().st_size / 1e6, 3),
        "sklearn_version": sklearn.__version__,
        "python_version": platform.python_version(),
    }
    with open(out_dir / "metadata.json", "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2, ensure_ascii=False)

    print(json.dumps(metadata, indent=2, ensure_ascii=False))
    return metadata


if __name__ == "__main__":
    main()