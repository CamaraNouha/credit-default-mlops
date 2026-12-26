"""Fiche du modèle en service, générée à partir de ses métadonnées."""

from fastapi import APIRouter, Depends

from app.model_loader import ModelBundle, get_bundle

router = APIRouter(tags=["model"])

MODEL_CARD_FIELDS = [
    "model_version",
    "architecture",
    "config",
    "params",
    "dataset_version",
    "dataset_sha256",
    "dvc_hash",
    "git_commit",
    "mlflow_run_id",
    "mlflow_model",
    "trained_at",
    "metrics",
    "decision",
    "data",
    "sklearn_version",
]


@router.get("/model-card")
def model_card(bundle: ModelBundle = Depends(get_bundle)) -> dict:
    card = {field: bundle.metadata.get(field) for field in MODEL_CARD_FIELDS}
    card["n_features"] = len(bundle.metadata.get("features", []))
    return card