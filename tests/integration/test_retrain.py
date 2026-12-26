"""Test d'intégration du réentraînement automatique (données -> MLflow -> règle de promotion).

MLflow utilise ici une base SQLite et un dossier d'artefacts temporaires :
le test rejoue en petit les scénarios du projet (v1, version inchangée, refus, v2).
"""

import json

import mlflow
import pytest
import yaml
from mlflow.tracking import MlflowClient

from src import retrain
from src.data import TARGET
from tests.conftest import _synthetic_data

RULES = {"min_roc_auc": 0.75, "min_f1_macro": 0.65, "max_latency_p95_ms": 1000,
         "max_auc_drop_vs_production": 0.005}
CONFIG = {
    "name": "C-test",
    "seed": 0,
    "split": {"test_size": 0.2, "val_size": 0.2},
    "model": {"architecture": "RandomForestClassifier",
              "params": {"n_estimators": 10, "max_depth": 3, "class_weight": "balanced"}},
    "decision": {"threshold": 0.5, "approve_below": 0.35, "refuse_from": 0.6},
}


def write_yaml(path, content):
    path.write_text(yaml.safe_dump(content), encoding="utf-8")
    return path


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    raw, y = _synthetic_data(n=600, seed=2)
    raw.insert(0, "ID", range(1, len(raw) + 1))
    raw["SEX"] = 1
    raw[TARGET] = y
    raw.to_csv(tmp_path / "data.csv", index=False)
    write_yaml(tmp_path / "data.csv.dvc", {
        "outs": [{"md5": "a" * 32, "size": 1, "hash": "md5", "path": "data.csv"}],
        "meta": {"version": "D-test"},
    })
    write_yaml(tmp_path / "rules.yaml", RULES)
    write_yaml(tmp_path / "config.yaml", CONFIG)

    monkeypatch.setenv("MLOPS_ROOT", str(tmp_path))
    monkeypatch.setenv("MLFLOW_ARTIFACT_ROOT", (tmp_path / "artifacts").as_uri())
    monkeypatch.setenv("GITHUB_OUTPUT", str(tmp_path / "github_output"))
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(tmp_path / "summary.md"))
    mlflow.set_tracking_uri(f"sqlite:///{tmp_path / 'mlflow.db'}")
    yield tmp_path
    mlflow.set_tracking_uri(None)


def run(workspace):
    return retrain.main([
        "--config", "config.yaml", "--rules", "rules.yaml", "--data", "data.csv",
        "--dvc-file", "data.csv.dvc", "--output-dir", "models",
    ])


def production_version():
    return int(MlflowClient().get_model_version_by_alias(retrain.MODEL_NAME, retrain.PRODUCTION_ALIAS).version)


def test_retraining_scenarios(workspace):
    # 1. Premier entraînement : aucune version en service -> v1 enregistrée et promue.
    assert run(workspace) == 0
    metadata = json.loads((workspace / "models" / "metadata.json").read_text(encoding="utf-8"))
    assert metadata["model_version"] == "v1"
    assert metadata["dataset_version"] == "D-test"
    assert metadata["dvc_hash"] == "a" * 32
    assert len(metadata["mlflow_run_id"]) == 32
    assert production_version() == 1
    assert "status=promoted" in (workspace / "github_output").read_text(encoding="utf-8")

    # 2. Rien n'a changé (ex. modification du README) -> pas de nouvelle version.
    assert run(workspace) == 0
    assert production_version() == 1

    # 3. Règle impossible à satisfaire -> refus contrôlé, v1 reste en service.
    write_yaml(workspace / "rules.yaml", {**RULES, "min_roc_auc": 1.01})
    write_yaml(workspace / "config.yaml", {**CONFIG, "name": "C-refus"})
    assert run(workspace) == 1
    assert production_version() == 1
    refused = mlflow.search_runs(experiment_names=[retrain.EXPERIMENT_NAME],
                                 filter_string="tags.promotion = 'refusee'")
    assert len(refused) == 1  # le candidat refusé est conservé dans MLflow

    # 4. Nouvelle configuration valable -> v2 enregistrée et promue.
    write_yaml(workspace / "rules.yaml", RULES)
    write_yaml(workspace / "config.yaml", {**CONFIG, "name": "C-test-2",
               "model": {**CONFIG["model"], "params": {**CONFIG["model"]["params"], "max_depth": 4}}})
    assert run(workspace) == 0
    assert production_version() == 2
    metadata = json.loads((workspace / "models" / "metadata.json").read_text(encoding="utf-8"))
    assert metadata["model_version"] == "v2"
    assert metadata["promotion"]["previous_version"] == "v1"


def test_dvc_file_without_version_is_rejected(tmp_path):
    path = write_yaml(tmp_path / "x.dvc", {"outs": [{"md5": "b" * 32, "path": "x"}]})
    with pytest.raises(ValueError, match="meta"):
        retrain.read_dvc_file(path)