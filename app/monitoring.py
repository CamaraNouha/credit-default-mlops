"""Métriques Prometheus de l'API : volume, latence, erreurs, entrées rejetées, décisions."""

import time

from fastapi import APIRouter, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest

REQUESTS = Counter(
    "credit_api_requests_total", "Requêtes HTTP traitées", ["method", "route", "status"]
)
LATENCY = Histogram(
    "credit_api_request_duration_seconds",
    "Durée de traitement des requêtes",
    ["route"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5),
)
REJECTED_INPUTS = Counter(
    "credit_api_rejected_inputs_total", "Entrées refusées par la validation (erreurs 422)", ["route"]
)
PREDICTIONS = Counter("credit_api_predictions_total", "Prédictions servies, par décision", ["decision"])
MODEL_INFO = Gauge("credit_api_model_info", "Modèle chargé (valeur 1, version en étiquette)", ["version"])

# Séries créées à 0 dès le démarrage : sans cela, Prometheus ne verrait pas le passage de 0 à 1
# et la première entrée rejetée échapperait au calcul de increase() (et donc à l'alerte).
REJECTED_INPUTS.labels("/predict")
for _decision in ("ACCORD", "ETUDE_MANUELLE", "REFUS"):
    PREDICTIONS.labels(_decision)

router = APIRouter(tags=["monitoring"])


@router.get("/metrics", include_in_schema=False)
def metrics() -> Response:
    """Point de collecte lu par Prometheus."""
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


def route_label(request: Request) -> str:
    """Modèle de route (ex. /predict) plutôt que l'URL brute, pour limiter le nombre de séries."""
    route = request.scope.get("route")
    path = getattr(route, "path", None)
    if path is None:
        return "autre"  # fichiers de l'interface, routes inexistantes (404)
    return path or "interface"


async def metrics_middleware(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    route = route_label(request)
    if route != "/metrics":
        REQUESTS.labels(request.method, route, str(response.status_code)).inc()
        LATENCY.labels(route).observe(time.perf_counter() - start)
    return response