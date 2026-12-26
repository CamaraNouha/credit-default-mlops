"""Test d'intégration de bout en bout côté ML :
données -> entraînement -> artefacts -> l'API sert le modèle produit."""

import pytest
import yaml
from fastapi.testclient import TestClient

from app.config import settings
from app.main import app
from src.data import TARGET
from src.preprocessing import FEATURE_COLUMNS
from src.train import main as train_main
from tests.conftest import VALID_CLIENT, _synthetic_data

TEST_CONFIG = {
    "name": "C-test",
    "seed": 0,
    "split": {"test_size": 0.15, "val_size": 0.15},
    "model": {
        "architecture": "RandomForestClassifier",
        "params": {"n_estimators": 10, "max_depth": 3, "class_weight": "balanced"},
    },
    "decision": {"threshold": 0.5, "approve_below": 0.35, "refuse_from": 0.6},
}


@pytest.fixture(scope="module")
def trained(tmp_path_factory):
    """Lance src.train sur un petit CSV synthétique, comme le ferait la CI."""
    tmp = tmp_path_factory.mktemp("training")

    raw, y = _synthetic_data(n=400, seed=1)
    raw["SEX"] = 1        # présente dans les vraies données, doit être ignorée
    raw[TARGET] = y
    data_path = tmp / "data.csv"
    raw.to_csv(data_path, index=False)

    config_path = tmp / "config.yaml"
    config_path.write_text(yaml.safe_dump(TEST_CONFIG), encoding="utf-8")

    out_dir = tmp / "models"
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("MLOPS_ROOT", str(tmp))  # le dossier temporaire devient la zone autorisée
        metadata = train_main([
            "--config", str(config_path),
            "--data", str(data_path),
            "--model-version", "v-test",
            "--dataset-version", "D-test",
            "--output-dir", str(out_dir),
        ])
    return out_dir, metadata


def test_training_writes_model_and_metadata(trained):
    out_dir, _ = trained
    assert (out_dir / "model.joblib").exists()
    assert (out_dir / "metadata.json").exists()


def test_metadata_describes_the_trained_model(trained):
    _, metadata = trained
    assert metadata["model_version"] == "v-test"
    assert metadata["config"] == "C-test"
    assert metadata["dataset_version"] == "D-test"
    assert metadata["features"] == FEATURE_COLUMNS
    assert len(metadata["dataset_sha256"]) == 64
    assert {"validation", "test"} <= metadata["metrics"].keys()
    assert "latence_ms_p50" in metadata["inference"]


def test_split_sizes_add_up(trained):
    _, metadata = trained
    data = metadata["data"]
    assert data["n_train"] + data["n_val"] + data["n_test"] == data["n_total"]


def test_api_serves_the_freshly_trained_model(trained, monkeypatch):
    out_dir, _ = trained
    monkeypatch.setattr(settings, "model_dir", out_dir)
    with TestClient(app) as client:
        response = client.post("/predict", json=VALID_CLIENT)
    assert response.status_code == 200
    assert response.json()["model_version"] == "v-test"



def test_api_serves_portfolio_statistics_of_the_trained_model(trained, monkeypatch):
    out_dir, metadata = trained
    monkeypatch.setattr(settings, "model_dir", out_dir)
    with TestClient(app) as client:
        response = client.get("/portfolio")
    assert response.status_code == 200
    body = response.json()
    assert body["model_version"] == "v-test"
    assert body["n_clients"] == metadata["data"]["n_test"]
    assert {d["decision"] for d in body["decisions"]} == {"ACCORD", "ETUDE_MANUELLE", "REFUS"}