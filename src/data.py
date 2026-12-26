"""Chargement du dataset brut UCI « Default of Credit Card Clients »."""

from pathlib import Path

import pandas as pd

RAW_PATH = Path("data/raw/credit_default.xls")
TARGET = "default"

# PAY_1 n'existe pas dans le fichier original (la colonne s'appelle PAY_0) :
# on renomme pour avoir une série cohérente PAY_1 ... PAY_6.
RENAME_MAP = {
    "PAY_0": "PAY_1",
    "default payment next month": TARGET,
}


def load_raw(path: str | Path = RAW_PATH, keep_id: bool = False) -> pd.DataFrame:
    """Charge le dataset brut (.xls d'origine ou .csv) et normalise les noms de colonnes.

    keep_id=True conserve la colonne ID : elle sert à découper train/validation/test
    de façon stable d'une version des données à l'autre (voir src.train.split_by_id).
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(
            f"Dataset introuvable : {path}. "
            "Téléchargez-le depuis l'UCI (voir README) et placez-le dans data/raw/."
        )

    if path.suffix.lower() == ".csv":
        df = pd.read_csv(path)
    else:
        # Dans le .xls d'origine, les vrais noms de colonnes sont sur la 2e ligne.
        df = pd.read_excel(path, header=1, engine="calamine")

    df = df.rename(columns=RENAME_MAP)

    # ID est un simple identifiant de ligne : aucune valeur prédictive.
    if "ID" in df.columns and not keep_id:
        df = df.drop(columns="ID")

    return df