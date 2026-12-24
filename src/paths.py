"""Validation des chemins reçus en argument (protection contre le path traversal)."""

import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def allowed_root() -> Path:
    """Dossier dans lequel les scripts ont le droit de lire et d'écrire.

    Par défaut la racine du projet ; surchargeable (tests, CI) via MLOPS_ROOT.
    """
    return Path(os.getenv("MLOPS_ROOT", PROJECT_ROOT)).resolve()


def safe_path(path: str | Path) -> Path:
    """Renvoie le chemin absolu s'il reste dans le dossier autorisé, sinon refuse."""
    root = allowed_root()
    resolved = (root / path).resolve()
    if not resolved.is_relative_to(root):
        raise ValueError(f"Chemin refusé (en dehors de {root}) : {path}")
    return resolved