"""Smoke test : vérifie qu'une instance déployée de l'application répond correctement.

Usage :
    python scripts/smoke_test.py http://localhost:8000
    python scripts/smoke_test.py http://localhost:8000 v1            # vérifie aussi la version servie
    python scripts/smoke_test.py http://34.0.0.1 v1 --wait 300       # attend jusqu'à 300 s que le service réponde

Code de sortie 0 si tout passe, 1 sinon (utilisable tel quel en CI).
N'utilise que la bibliothèque standard : il tourne sur n'importe quelle machine avec Python.
"""

import argparse
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


def call(method: str, url: str, payload=None):
    """Renvoie (code HTTP, corps JSON) ; (0, None) si le serveur est injoignable."""
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    request = urllib.request.Request(
        url, data=data, method=method, headers={"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return response.status, json.loads(response.read() or b"null")
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read() or b"null")
    except (urllib.error.URLError, TimeoutError, ConnectionError, OSError):
        return 0, None


def wait_until_healthy(base_url: str, wait_seconds: int) -> bool:
    """Interroge /health toutes les 5 s jusqu'à obtenir 200, ou jusqu'à la fin du délai."""
    deadline = time.monotonic() + wait_seconds
    while True:
        status, _ = call("GET", f"{base_url}/health")
        if status == 200:
            return True
        if time.monotonic() >= deadline:
            return False
        print(f"  /health pas encore prêt (code {status or 'injoignable'}), nouvel essai dans 5 s...")
        time.sleep(5)


def main() -> int:
    parser = argparse.ArgumentParser(description="Smoke test d'une instance déployée.")
    parser.add_argument("base_url", help="URL de base, ex. http://localhost:8000")
    parser.add_argument("expected_version", nargs="?", help="Version de modèle attendue, ex. v1")
    parser.add_argument("--wait", type=int, default=0, help="Secondes d'attente maximale avant le test")
    args = parser.parse_args()
    base_url = args.base_url.rstrip("/")

    if args.wait and not wait_until_healthy(base_url, args.wait):
        print(f"[ÉCHEC] {base_url}/health ne répond pas après {args.wait} s.")
        return 1

    checks = []
    status, health = call("GET", f"{base_url}/health")
    if status == 0:
        print(f"[ÉCHEC] {base_url} est injoignable (serveur arrêté, mauvaise URL ou réseau bloqué).")
        return 1

    served_version = health.get("model_version") if isinstance(health, dict) else None
    checks.append(("GET /health -> 200 et status ok",
                   status == 200 and isinstance(health, dict) and health.get("status") == "ok"))
    if args.expected_version:
        checks.append((f"version servie = {args.expected_version}", served_version == args.expected_version))

    client = json.loads((EXAMPLES / "client_risque.json").read_text(encoding="utf-8"))
    status, prediction = call("POST", f"{base_url}/predict", client)
    checks.append(("POST /predict (entrée valide) -> 200",
                   status == 200 and isinstance(prediction, dict) and "probabilite_defaut" in prediction))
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