"""Statistiques de portefeuille calculées sur le jeu de test (pour le tableau de bord).

Elles décrivent comment le modèle se comporte sur des clients jamais vus à l'entraînement :
répartition des décisions, défaut réellement observé par classe de risque, distribution des scores,
et suivi par tranche d'âge (contrôle d'équité).
"""

import numpy as np
import pandas as pd

# Classes de risque (bornes de PD), alignées sur les seuils de décision 0,35 et 0,60.
RISK_CLASSES = [
    ("A", 0.00, 0.15),
    ("B", 0.15, 0.35),
    ("C", 0.35, 0.50),
    ("D", 0.50, 0.60),
    ("E", 0.60, 0.75),
    ("F", 0.75, 1.00),
]

AGE_BANDS = [("18-24", 18, 25), ("25-34", 25, 35), ("35-44", 35, 45), ("45-54", 45, 55), ("55+", 55, 200)]

DECISIONS = ["ACCORD", "ETUDE_MANUELLE", "REFUS"]


def _rate(series: pd.Series):
    """Moyenne arrondie, ou None si le groupe est vide."""
    return round(float(series.mean()), 4) if len(series) else None


def assign_decisions(proba, approve_below: float, refuse_from: float) -> np.ndarray:
    """Même règle que l'API (app/services/predictor.py), appliquée à tout un portefeuille."""
    proba = np.asarray(proba)
    return np.select([proba < approve_below, proba >= refuse_from], ["ACCORD", "REFUS"], "ETUDE_MANUELLE")


def build_portfolio(X: pd.DataFrame, y, proba, decision_cfg: dict) -> dict:
    df = pd.DataFrame({
        "pd": np.asarray(proba, dtype=float),
        "defaut": np.asarray(y, dtype=int),
        "plafond": X["LIMIT_BAL"].to_numpy(dtype=float),
        "age": X["AGE"].to_numpy(dtype=float),
    })
    df["decision"] = assign_decisions(df["pd"], decision_cfg["approve_below"], decision_cfg["refuse_from"])
    n = len(df)

    decisions = []
    for name in DECISIONS:
        group = df[df["decision"] == name]
        decisions.append({
            "decision": name,
            "n": int(len(group)),
            "part": round(len(group) / n, 4) if n else 0.0,
            "pd_moyenne": _rate(group["pd"]),
            "taux_defaut_observe": _rate(group["defaut"]),
            "encours": float(group["plafond"].sum()),
        })

    risk_classes = []
    for label, low, high in RISK_CLASSES:
        upper = df["pd"] <= high if high >= 1.0 else df["pd"] < high
        group = df[(df["pd"] >= low) & upper]
        risk_classes.append({
            "classe": label,
            "pd_min": low,
            "pd_max": high,
            "n": int(len(group)),
            "pd_moyenne": _rate(group["pd"]),
            "taux_defaut_observe": _rate(group["defaut"]),
        })

    edges = np.linspace(0, 1, 21)
    bins = np.clip(np.digitize(df["pd"], edges[1:-1]), 0, 19)
    histogram = []
    for i in range(20):
        in_bin = df[bins == i]
        histogram.append({
            "debut": round(float(edges[i]), 2),
            "fin": round(float(edges[i + 1]), 2),
            "n_defaut": int(in_bin["defaut"].sum()),
            "n_sain": int((in_bin["defaut"] == 0).sum()),
        })

    age_bands = []
    for label, low, high in AGE_BANDS:
        group = df[(df["age"] >= low) & (df["age"] < high)]
        age_bands.append({
            "tranche": label,
            "n": int(len(group)),
            "pd_moyenne": _rate(group["pd"]),
            "taux_refus": _rate(group["decision"] == "REFUS"),
            "taux_defaut_observe": _rate(group["defaut"]),
        })

    return {
        "source": "jeu de test (clients non vus à l'entraînement)",
        "n_clients": int(n),
        "taux_defaut_observe": _rate(df["defaut"]),
        "pd_moyenne": _rate(df["pd"]),
        "encours_total": float(df["plafond"].sum()),
        "plafond_moyen": round(float(df["plafond"].mean()), 0) if n else None,
        "decisions": decisions,
        "classes_risque": risk_classes,
        "distribution_pd": histogram,
        "tranches_age": age_bands,
    }