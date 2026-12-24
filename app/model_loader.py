"""Chargement du modèle et de ses métadonnées."""

import json
from dataclasses import dataclass
from pathlib import Path

import joblib
from fastapi import HTTPException, Request

from src.preprocessing import FEATURE_COLUMNS


@dataclass
class ModelBundle:
    model: object
    metadata: dict

    @property
    def version(self) -> str:
        return self.metadata["model_version"]


def load_bundle(model_dir: Path) -> ModelBundle:
    model_path = model_dir / "model.joblib"
    metadata_path = model_dir / "metadata.json"
    for path in (model_path, metadata_path):
        if not path.exists():
            raise FileNotFoundError(f"Fichier manquant : {path}. Lancez d'abord src.train.")

    with open(metadata_path, encoding="utf-8") as f:
        metadata = json.load(f)

    # Garde-fou : le modèle doit attendre exactement les colonnes produites par le prétraitement.
    if metadata.get("features") != FEATURE_COLUMNS:
        raise ValueError("Les colonnes du modèle ne correspondent pas au prétraitement actuel.")

    return ModelBundle(model=joblib.load(model_path), metadata=metadata)


def get_bundle(request: Request) -> ModelBundle:
    """Dépendance FastAPI : renvoie le modèle chargé ou une erreur 503."""
    bundle = getattr(request.app.state, "bundle", None)
    if bundle is None:
        raise HTTPException(status_code=503, detail="Modèle non chargé, réessayez plus tard.")
    return bundle