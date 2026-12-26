"""Validation des données avant tout réentraînement.

Usage :
    python -m src.validate_data --data data/credit_default.csv

Code de sortie 1 si une règle n'est pas respectée : le pipeline s'arrête avant
l'entraînement, et la version en service ne change pas.
"""

import argparse
import sys

import pandas as pd

from src.data import TARGET, load_raw
from src.paths import safe_path
from src.preprocessing import BILL_COLS, PAY_AMT_COLS, PAY_STATUS_COLS, RAW_FEATURES

REQUIRED_COLUMNS = ["ID", "SEX", *RAW_FEATURES, TARGET]
MIN_ROWS = 10_000
DEFAULT_RATE_RANGE = (0.05, 0.50)  # le taux de défaut observé est d'environ 22 %


def _range_check(df: pd.DataFrame, columns, low, high, label: str) -> list[str]:
    values = df[columns]
    bad = int(((values < low) | (values > high)).any(axis=1).sum())
    return [f"{label} : {bad} lignes hors de [{low}, {high}]"] if bad else []


def validate(df: pd.DataFrame, min_rows: int = MIN_ROWS) -> list[str]:
    """Renvoie la liste des problèmes trouvés (liste vide = données valides)."""
    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        return [f"Colonnes manquantes : {missing}"]

    errors = []
    if len(df) < min_rows:
        errors.append(f"Trop peu de lignes : {len(df)} (minimum {min_rows})")

    nulls = int(df[REQUIRED_COLUMNS].isna().sum().sum())
    if nulls:
        errors.append(f"Valeurs manquantes : {nulls}")
        return errors  # les contrôles suivants n'ont pas de sens avec des trous

    duplicated_ids = int(df["ID"].duplicated().sum())
    if duplicated_ids:
        errors.append(f"Identifiants ID en double : {duplicated_ids}")

    if not df[TARGET].isin([0, 1]).all():
        errors.append(f"La cible '{TARGET}' doit valoir 0 ou 1")
    else:
        rate = float(df[TARGET].mean())
        low, high = DEFAULT_RATE_RANGE
        if not low <= rate <= high:
            errors.append(f"Taux de défaut anormal : {rate:.1%} (attendu entre {low:.0%} et {high:.0%})")

    if not df["SEX"].isin([1, 2]).all():
        errors.append("SEX doit valoir 1 ou 2")
    errors += _range_check(df, ["LIMIT_BAL"], 1, 10_000_000, "LIMIT_BAL")
    errors += _range_check(df, ["AGE"], 18, 100, "AGE")
    errors += _range_check(df, PAY_STATUS_COLS, -2, 9, "Statuts de paiement PAY_1..PAY_6")
    errors += _range_check(df, PAY_AMT_COLS, 0, 10_000_000, "Paiements PAY_AMT1..PAY_AMT6")
    errors += _range_check(df, BILL_COLS, -10_000_000, 10_000_000, "Factures BILL_AMT1..BILL_AMT6")
    return errors


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Valide le jeu de données d'entraînement.")
    parser.add_argument("--data", required=True)
    parser.add_argument("--min-rows", type=int, default=MIN_ROWS)
    args = parser.parse_args(argv)

    df = load_raw(safe_path(args.data), keep_id=True)
    errors = validate(df, args.min_rows)
    if errors:
        print("Données REFUSÉES :")
        for error in errors:
            print(f"  - {error}")
        return 1
    print(f"Données valides : {len(df)} lignes, taux de défaut {df[TARGET].mean():.1%}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())