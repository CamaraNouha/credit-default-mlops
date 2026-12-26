"""Construit une version du jeu de données suivie par DVC.

Usage (depuis la racine du projet, après scripts/download_data.py) :
    python scripts/make_dataset.py D1    # 20 000 premiers clients (ID 1 à 20 000)
    python scripts/make_dataset.py D2    # D1 + 10 000 nouveaux clients (30 000)

Le script écrit data/credit_default.csv, lance `dvc add`, puis inscrit la version
dans data/credit_default.csv.dvc (champ meta.version), lu par le réentraînement.
Il reste ensuite à faire : dvc push, puis git add / commit du fichier .dvc.
"""

import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.data import RAW_PATH, load_raw  # noqa: E402

VERSIONS = {"D1": 20_000, "D2": 30_000}  # nombre de clients (par ID croissant)
CSV_PATH = ROOT / "data" / "credit_default.csv"
DVC_PATH = CSV_PATH.with_name(CSV_PATH.name + ".dvc")


def main() -> int:
    if len(sys.argv) != 2 or sys.argv[1] not in VERSIONS:
        print(f"Usage : python scripts/make_dataset.py {{{'|'.join(VERSIONS)}}}")
        return 1
    version = sys.argv[1]

    df = load_raw(ROOT / RAW_PATH, keep_id=True).sort_values("ID")
    subset = df[df["ID"] <= VERSIONS[version]]
    subset.to_csv(CSV_PATH, index=False)
    print(f"{version} : {len(subset)} clients écrits dans {CSV_PATH.relative_to(ROOT)}")

    subprocess.run(["dvc", "add", str(CSV_PATH.relative_to(ROOT))], cwd=ROOT, check=True)

    with open(DVC_PATH, encoding="utf-8") as f:
        content = yaml.safe_load(f)
    content["meta"] = {"version": version, "n_clients": len(subset)}
    with open(DVC_PATH, "w", encoding="utf-8") as f:
        yaml.safe_dump(content, f, sort_keys=False)
    print(f"{DVC_PATH.relative_to(ROOT)} : version {version} enregistrée.")
    return 0


if __name__ == "__main__":
    sys.exit(main())