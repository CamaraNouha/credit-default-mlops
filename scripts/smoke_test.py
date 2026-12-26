"""Smoke test : vérifie qu'une instance déployée de l'application répond correctement.

Usage :
    python scripts/smoke_test.py http://localhost:8000
    python scripts/smoke_test.py http://localhost:8000 v1     # vérifie aussi la version servie

Code de sortie 0 si tout passe, 1 sinon (utilisable tel quel en CI).
N'utilise que la bibliothèque standard : il tourne sur n'importe quelle machine avec Python.
"""

import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


def call(method: str, url: str, payload=None):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    request = urllib.request.Request(
        url, data=data, method=method, headers={"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return response.status, json.loads(response.read() or b"null")
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read() or b"null")


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    base_url = sys.argv[1].rstrip("/")
    expected_version = sys.argv[2] if len(sys.argv) > 2 else None
    checks = []

    status, health = call("GET", f"{base_url}/health")
    served_version = health.get("model_version") if isinstance(health, dict) else None
    checks.append(("GET /health -> 200 et status ok", status == 200 and health.get("status") == "ok"))
    if expected_version:
        checks.append((f"version servie = {expected_version}", served_version == expected_version))

    client = json.loads((EXAMPLES / "client_risque.json").read_text(encoding="utf-8"))
    status, prediction = call("POST", f"{base_url}/predict", client)
    checks.append(("POST /predict (entrée valide) -> 200", status == 200 and "probabilite_defaut" in prediction))
    checks.append(("version de /predict = version de /health",
                   isinstance(prediction, dict) and prediction.get("model_version") == served_version))

    status, _ = call("POST", f"{base_url}/predict", {})
    checks.append(("POST /predict (entrée vide) -> 422", status == 422))

    status, _ = call("POST", f"{base_url}/predict", client)
    checks.append(("POST /predict valide après une erreur -> 200", status == 200))

    for name, ok in checks:
        print(f"[{'OK   ' if ok else 'ÉCHEC'}] {name}")
    if all(ok for _, ok in checks):
        print(f"Smoke test réussi sur {base_url} (modèle {served_version}).")
        return 0
    print(f"Smoke test en échec sur {base_url}.")
    return 1


if __name__ == "__main__":
    sys.exit(main())