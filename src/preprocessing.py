"""Prétraitement partagé par l'entraînement ET l'API.

Le même code est utilisé dans les deux cas pour éviter tout écart entre les
données vues à l'entraînement et celles reçues en production.
"""

import pandas as pd

from src.data import TARGET

PAY_STATUS_COLS = [f"PAY_{i}" for i in range(1, 7)]
BILL_COLS = [f"BILL_AMT{i}" for i in range(1, 7)]
PAY_AMT_COLS = [f"PAY_AMT{i}" for i in range(1, 7)]

# Colonnes attendues en entrée (SEX est accepté mais ignoré).
RAW_FEATURES = [
    "LIMIT_BAL", "EDUCATION", "MARRIAGE", "AGE",
    *PAY_STATUS_COLS, *BILL_COLS, *PAY_AMT_COLS,
]
DROPPED_COLUMNS = ["SEX"]  # retirée pour des raisons d'équité
ENGINEERED_FEATURES = ["MAX_RETARD", "NB_MOIS_RETARD", "TAUX_UTILISATION"]

# Ordre EXACT des colonnes données au modèle.
FEATURE_COLUMNS = RAW_FEATURES + ENGINEERED_FEATURES

EDUCATION_DOCUMENTED = [1, 2, 3, 4]
EDUCATION_OTHER = 4
MARRIAGE_DOCUMENTED = [1, 2, 3]
MARRIAGE_OTHER = 3
PAY_MIN, PAY_MAX = -2, 8


def check_columns(df: pd.DataFrame) -> None:
    """Vérifie que toutes les colonnes nécessaires sont présentes."""
    missing = [col for col in RAW_FEATURES if col not in df.columns]
    if missing:
        raise ValueError(f"Colonnes manquantes : {missing}")


def clean(df: pd.DataFrame) -> pd.DataFrame:
    """Nettoie les données sans modifier le DataFrame d'origine."""
    check_columns(df)
    out = df.drop(columns=[c for c in DROPPED_COLUMNS if c in df.columns]).copy()

    # Codes non documentés -> catégorie « autre »
    out.loc[~out["EDUCATION"].isin(EDUCATION_DOCUMENTED), "EDUCATION"] = EDUCATION_OTHER
    out.loc[~out["MARRIAGE"].isin(MARRIAGE_DOCUMENTED), "MARRIAGE"] = MARRIAGE_OTHER

    # Statuts de paiement bornés à la plage observée
    out[PAY_STATUS_COLS] = out[PAY_STATUS_COLS].clip(PAY_MIN, PAY_MAX)
    return out


def add_features(df: pd.DataFrame) -> pd.DataFrame:
    """Ajoute les variables construites à partir de l'historique."""
    out = df.copy()
    pay = out[PAY_STATUS_COLS]

    out["MAX_RETARD"] = pay.max(axis=1).clip(lower=0)
    out["NB_MOIS_RETARD"] = (pay >= 1).sum(axis=1)

    # Plafond > 0 en pratique ; garde-fou contre une division par zéro.
    limit = out["LIMIT_BAL"]
    out["TAUX_UTILISATION"] = (out["BILL_AMT1"] / limit).where(limit > 0, 0.0)
    return out


def preprocess(df: pd.DataFrame) -> pd.DataFrame:
    """Données brutes -> matrice X prête pour le modèle (colonnes dans l'ordre)."""
    return add_features(clean(df))[FEATURE_COLUMNS]


def prepare_training_data(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    """Prépare X et y pour l'entraînement (retire aussi les doublons)."""
    if TARGET not in df.columns:
        raise ValueError(f"Colonne cible '{TARGET}' absente")
    deduplicated = df.drop_duplicates()
    X = preprocess(deduplicated)
    y = deduplicated[TARGET].astype(int)
    return X, y