"""Fixtures partagées par les tests."""

import json
import os

import joblib
import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from sklearn.ensemble import RandomForestClassifier

from app.config import settings
from app.main import app
from src.preprocessing import FEATURE_COLUMNS, preprocess


# Pas de télémétrie MLflow pendant les tests (CI hors ligne).
os.environ.setdefault("MLFLOW_DISABLE_TELEMETRY", "true")
TEST_MODEL_VERSION = "test-v0"

VALID_CLIENT = {
    "LIMIT_BAL": 200000, "EDUCATION": 1, "MARRIAGE": 2, "AGE": 35,
    "PAY_1": -1, "PAY_2": -1, "PAY_3": -1, "PAY_4": -1, "PAY_5": -1, "PAY_6": -1,
    "BILL_AMT1": 5000, "BILL_AMT2": 4800, "BILL_AMT3": 5200,
    "BILL_AMT4": 4900, "BILL_AMT5": 5100, "BILL_AMT6": 5000,
    "PAY_AMT1": 5000, "PAY_AMT2": 4800, "PAY_AMT3": 5200,
    "PAY_AMT4": 4900, "PAY_AMT5": 5100, "PAY_AMT6": 5000,
}


def _synthetic_data(n: int = 400, seed: int = 0):
    """Données synthétiques au format du vrai dataset (la CI n'a pas accès aux vraies)."""
    rng = np.random.default_rng(seed)
    raw = pd.DataFrame({
        "LIMIT_BAL": rng.integers(10_000, 500_000, n),
        "EDUCATION": rng.integers(1, 5, n),
        "MARRIAGE": rng.integers(1, 4, n),
        "AGE": rng.integers(21, 70, n),
        **{f"PAY_{i}": rng.integers(-2, 4, n) for i in range(1, 7)},
        **{f"BILL_AMT{i}": rng.integers(-1_000, 100_000, n) for i in range(1, 7)},
        **{f"PAY_AMT{i}": rng.integers(0, 20_000, n) for i in range(1, 7)},
    })
    # Cible simple et apprenable : un retard le dernier mois => défaut.
    y = (raw["PAY_1"] >= 1).astype(int)
    return raw, y


@pytest.fixture(scope="session")
def model_dir(tmp_path_factory):
    """Entraîne un petit modèle de test et l'enregistre comme le ferait src.train."""
    directory = tmp_path_factory.mktemp("model")
    raw, y = _synthetic_data()
    model = RandomForestClassifier(n_estimators=20, max_depth=3, random_state=0)
    model.fit(preprocess(raw), y)

    joblib.dump(model, directory / "model.joblib")
    metadata = {
        "model_version": TEST_MODEL_VERSION,
        "architecture": "RandomForestClassifier",
        "features": FEATURE_COLUMNS,
        "decision": {"threshold": 0.5, "approve_below": 0.35, "refuse_from": 0.6},
    }
    (directory / "metadata.json").write_text(json.dumps(metadata), encoding="utf-8")
    return directory


@pytest.fixture
def client(model_dir, monkeypatch):
    """Client HTTP de test, avec le modèle de test chargé au démarrage."""
    monkeypatch.setattr(settings, "model_dir", model_dir)
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def client_without_model(tmp_path, monkeypatch):
    """Client HTTP de test démarré avec un dossier de modèle vide."""
    monkeypatch.setattr(settings, "model_dir", tmp_path)
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def valid_client():
    return dict(VALID_CLIENT)