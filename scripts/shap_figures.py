"""Figures d'explicabilité globale (SHAP) pour le README et le rapport.

Usage (depuis la racine, avec le modèle en production et les données DVC) :
    gcloud storage cp gs://credit-risk-mlops-2627-ml/models/production/* models/
    dvc pull
    python scripts/shap_figures.py

Produit dans docs/figures/ :
    shap_importance.png : importance moyenne de chaque variable (moyenne des |valeurs SHAP|)
    shap_beeswarm.png   : effet de chaque variable selon sa valeur, client par client
"""

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # pas de fenêtre : on écrit directement des fichiers
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import joblib  # noqa: E402
import shap  # noqa: E402

from app.services.explainer import FEATURE_LABELS  # noqa: E402
from src.data import load_raw  # noqa: E402
from src.preprocessing import prepare_training_data  # noqa: E402
from src.train import split_by_id  # noqa: E402

MODEL_DIR = ROOT / "models"
DATA_PATH = ROOT / "data" / "credit_default.csv"
OUT_DIR = ROOT / "docs" / "figures"
N_CLIENTS = 1000


def main() -> None:
    model = joblib.load(MODEL_DIR / "model.joblib")
    metadata = json.loads((MODEL_DIR / "metadata.json").read_text(encoding="utf-8"))

    # Mêmes clients de test que lors de l'évaluation du modèle (jamais vus à l'entraînement).
    df = load_raw(DATA_PATH, keep_id=True)
    ids = df.pop("ID")
    X, _ = prepare_training_data(df)
    split = split_by_id(ids.loc[X.index], 0.15, 0.15)
    X_test = X[split == "test"].sample(n=N_CLIENTS, random_state=0)

    explanation = shap.TreeExplainer(model)(X_test)[:, :, 1]  # classe 1 = défaut
    explanation.feature_names = [FEATURE_LABELS[c] for c in X_test.columns]
    title = f"Modèle {metadata['model_version']} ({metadata['config']}, {metadata['dataset_version']})"

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    figures = [
        ("shap_importance", shap.plots.bar, "Effet moyen sur la probabilité de défaut (moyenne des |SHAP|)"),
        ("shap_beeswarm", shap.plots.beeswarm, "Effet sur la probabilité de défaut (valeur SHAP)"),
    ]
    for name, plot, xlabel in figures:
        plt.figure()
        plot(explanation, max_display=12, show=False)
        plt.xlabel(xlabel)
        plt.title(f"{title} - {N_CLIENTS} clients de test", fontsize=10)
        plt.tight_layout()
        path = OUT_DIR / f"{name}.png"
        plt.savefig(path, dpi=150, bbox_inches="tight")
        plt.close("all")
        print(f"Figure écrite : {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
