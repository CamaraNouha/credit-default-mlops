"""Comparaison de plusieurs algorithmes par validation croisée stratifiée.

Le jeu de test n'est PAS utilisé : il reste réservé à l'évaluation finale.

Usage (depuis la racine du projet) :
    python -m scripts.compare_models
"""

import io
import time
from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from sklearn.model_selection import StratifiedKFold, cross_validate  # noqa: E402

from src.data import load_raw  # noqa: E402
from src.evaluate import measure_inference  # noqa: E402
from src.models import build_model, for_serving  # noqa: E402
from src.preprocessing import prepare_training_data  # noqa: E402
from src.train import load_config, split_data  # noqa: E402

SEED = 42
OUT_DIR = Path("docs/figures")

# (libellé, architecture, hyperparamètres)
CANDIDATES = [
    ("Régression logistique", "LogisticRegression",
     {"class_weight": "balanced", "max_iter": 1000}),
    ("Arbre de décision (prof. 5)", "DecisionTreeClassifier",
     {"max_depth": 5, "class_weight": "balanced"}),
    ("Random Forest (prof. 5) - C1", "RandomForestClassifier",
     {"n_estimators": 100, "max_depth": 5, "class_weight": "balanced"}),
    ("Random Forest (prof. 10)", "RandomForestClassifier",
     {"n_estimators": 100, "max_depth": 10, "class_weight": "balanced"}),
    ("Gradient Boosting (HistGB)", "HistGradientBoostingClassifier",
     {"max_iter": 200, "learning_rate": 0.05, "class_weight": "balanced"}),
]


def model_size_mb(model) -> float:
    buffer = io.BytesIO()
    joblib.dump(model, buffer, compress=3)
    return buffer.tell() / 1e6


def main() -> None:
    cfg = load_config("configs/train_c1.yaml")
    X, y = prepare_training_data(load_raw())
    X_train, X_val, _, y_train, y_val, _ = split_data(
        X, y, cfg["split"]["test_size"], cfg["split"]["val_size"], SEED
    )
    # Même découpage que train.py ; on compare sur train + validation uniquement.
    X_dev = pd.concat([X_train, X_val])
    y_dev = pd.concat([y_train, y_val])
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)

    rows = []
    for label, architecture, params in CANDIDATES:
        print(f"-> {label} ...", flush=True)
        scores = cross_validate(
            build_model(architecture, params, SEED), X_dev, y_dev,
            cv=cv, scoring=["f1_macro", "roc_auc"],
        )

        # Modèle complet pour mesurer temps d'entraînement, latence et taille
        model = build_model(architecture, params, SEED)
        start = time.perf_counter()
        model.fit(X_dev, y_dev)
        fit_seconds = time.perf_counter() - start
        for_serving(model)
        inference = measure_inference(model, X_dev.head(1000))

        rows.append({
            "modele": label,
            "roc_auc": scores["test_roc_auc"].mean(),
            "roc_auc_std": scores["test_roc_auc"].std(),
            "f1_macro": scores["test_f1_macro"].mean(),
            "f1_macro_std": scores["test_f1_macro"].std(),
            "entrainement_s": fit_seconds,
            "latence_ms_p50": inference["latence_ms_p50"],
            "taille_mb": model_size_mb(model),
        })

    results = pd.DataFrame(rows).sort_values("roc_auc", ascending=False)
    print("\n" + results.round(4).to_string(index=False))

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    results.round(4).to_csv(OUT_DIR / "05_comparaison_modeles.csv", index=False)

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    for ax, metric in zip(axes, ["roc_auc", "f1_macro"]):
        ordered = results.sort_values(metric)
        ax.barh(ordered["modele"], ordered[metric],
                xerr=ordered[f"{metric}_std"], color="#4C72B0")
        ax.set_xlim(0.5, max(0.85, ordered[metric].max() + 0.03))
        ax.set_title(f"{metric} - validation croisée 5 plis")
    fig.tight_layout()
    fig.savefig(OUT_DIR / "05_comparaison_modeles.png", dpi=150)
    plt.close(fig)
    print(f"\nRésultats enregistrés dans {OUT_DIR}")


if __name__ == "__main__":
    main()