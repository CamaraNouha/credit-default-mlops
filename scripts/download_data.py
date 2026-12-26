"""Télécharge le dataset UCI « Default of Credit Card Clients » et vérifie son empreinte.

Usage (depuis la racine du projet) :
    python scripts/download_data.py

L'empreinte SHA-256 garantit que la CI entraîne sur exactement le même fichier
que celui utilisé en local (elle figure aussi dans models/metadata.json).
"""

import hashlib
import io
import sys
import urllib.request
import zipfile
from pathlib import Path

URL = "https://archive.ics.uci.edu/static/public/350/default+of+credit+card+clients.zip"
DEST = Path(__file__).resolve().parent.parent / "data" / "raw" / "credit_default.xls"
EXPECTED_SHA256 = "30c6be3abd8dcfd3e6096c828bad8c2f011238620f5369220bd60cfc82700933"


def main() -> int:
    print(f"Téléchargement de {URL} ...")
    with urllib.request.urlopen(URL, timeout=120) as response:
        archive = response.read()

    with zipfile.ZipFile(io.BytesIO(archive)) as zf:
        members = [name for name in zf.namelist() if name.lower().endswith(".xls")]
        if len(members) != 1:
            print(f"Archive inattendue : fichiers .xls trouvés = {members}")
            return 1
        data = zf.read(members[0])

    digest = hashlib.sha256(data).hexdigest()
    if digest != EXPECTED_SHA256:
        print(f"Empreinte inattendue : {digest}\nEmpreinte attendue   : {EXPECTED_SHA256}")
        return 1

    DEST.parent.mkdir(parents=True, exist_ok=True)
    DEST.write_bytes(data)
    print(f"Dataset enregistré dans {DEST} ({len(data)} octets, SHA-256 vérifié).")
    return 0


if __name__ == "__main__":
    sys.exit(main())