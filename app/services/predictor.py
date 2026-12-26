"""Prédiction et règle de décision en 3 zones."""

import pandas as pd

from app.model_loader import ModelBundle
from src.preprocessing import preprocess


def decide(proba: float, approve_below: float, refuse_from: float) -> str:
    if proba <= approve_below:
        return "ACCORD"
    if proba >= refuse_from:
        return "REFUS"
    return "ETUDE_MANUELLE"


def predict_client(bundle: ModelBundle, client: dict) -> dict:
    X = preprocess(pd.DataFrame([client]))
    proba = float(bundle.model.predict_proba(X)[0, 1])

    decision_cfg = bundle.metadata["decision"]
    prediction = int(proba >= decision_cfg["threshold"])

    return {
        "model_version": bundle.version,
        "probabilite_defaut": round(proba, 4),
        "prediction": prediction,
        "libelle": "Défaut probable" if prediction else "Pas de défaut",
        "decision": decide(proba, decision_cfg["approve_below"], decision_cfg["refuse_from"]),
        "seuils": {
            "accord_si_inferieur_a": decision_cfg["approve_below"],
            "refus_si_superieur_ou_egal_a": decision_cfg["refuse_from"],
        },
    }