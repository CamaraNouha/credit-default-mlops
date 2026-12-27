"""Explication d'une décision de crédit avec SHAP (IA explicable).

Pour un client donné, SHAP répartit l'écart entre le score de référence du modèle
et le score du client entre les variables : chaque contribution dit de combien de
points une variable a augmenté (+) ou diminué (-) la probabilité de défaut.
Propriété vérifiée par les tests : référence + somme des contributions = probabilité.
"""

import pandas as pd
import shap

from app.model_loader import ModelBundle
from src.preprocessing import FEATURE_COLUMNS, preprocess

TOP_FACTORS = 8

_MONTHS = {1: "dernier mois", **{i: f"il y a {i} mois" for i in range(2, 7)}}
FEATURE_LABELS = {
    "LIMIT_BAL": "Plafond de crédit",
    "EDUCATION": "Niveau d'études",
    "MARRIAGE": "Situation familiale",
    "AGE": "Âge",
    **{f"PAY_{i}": f"Statut de paiement ({_MONTHS[i]})" for i in range(1, 7)},
    **{f"BILL_AMT{i}": f"Facture ({_MONTHS[i]})" for i in range(1, 7)},
    **{f"PAY_AMT{i}": f"Remboursement ({_MONTHS[i]})" for i in range(1, 7)},
    "MAX_RETARD": "Retard maximal sur 6 mois",
    "NB_MOIS_RETARD": "Nombre de mois en retard (sur 6)",
    "TAUX_UTILISATION": "Taux d'utilisation du plafond",
}


def build_explainer(model):
    """Explainer SHAP exact pour les modèles à base d'arbres ; None pour les autres architectures."""
    try:
        return shap.TreeExplainer(model)
    except Exception:  # noqa: BLE001 - architecture non supportée par TreeExplainer
        return None


def explain_client(bundle: ModelBundle, explainer, client: dict) -> dict:
    X = preprocess(pd.DataFrame([client]))
    explanation = explainer(X)
    # Modèle binaire : on explique la classe 1 (défaut).
    contributions = explanation.values[0, :, 1]
    reference = float(explanation.base_values[0, 1])
    proba = float(bundle.model.predict_proba(X)[0, 1])

    factors = [
        {
            "variable": name,
            "libelle": FEATURE_LABELS[name],
            "valeur": float(X.iloc[0][name]),
            "contribution": round(float(value), 4),
        }
        for name, value in zip(FEATURE_COLUMNS, contributions)
    ]
    factors.sort(key=lambda f: abs(f["contribution"]), reverse=True)
    top, rest = factors[:TOP_FACTORS], factors[TOP_FACTORS:]

    return {
        "model_version": bundle.version,
        "probabilite_defaut": round(proba, 4),
        "score_reference": round(reference, 4),
        "facteurs": top,
        "autres_facteurs": round(sum(f["contribution"] for f in rest), 4),
        "methode": "SHAP (TreeExplainer, valeurs exactes)",
    }
