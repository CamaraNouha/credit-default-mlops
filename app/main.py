"""Point d'entrée de l'application FastAPI."""

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.errors import translate
from app.model_loader import load_bundle
from app.monitoring import MODEL_INFO, REJECTED_INPUTS, metrics_middleware, route_label
from app.monitoring import router as monitoring_router
from app.routers import explain, health, model_card, portfolio, predict
from app.services.explainer import build_explainer

logging.basicConfig(level=settings.log_level)
logger = logging.getLogger("app")

STATIC_DIR = Path(__file__).parent / "static"


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        app.state.bundle = load_bundle(settings.model_dir)
        MODEL_INFO.labels(app.state.bundle.version).set(1)
        app.state.explainer = build_explainer(app.state.bundle.model)
        logger.info("Modèle %s chargé depuis %s", app.state.bundle.version, settings.model_dir)
    except (FileNotFoundError, ValueError) as exc:
        app.state.bundle = None
        app.state.explainer = None
        logger.error("Modèle non chargé : %s", exc)
    yield


app = FastAPI(title=settings.app_name, version="1.0.0", lifespan=lifespan)
app.middleware("http")(metrics_middleware)


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """Erreur 422 explicite : quel champ, quel problème, quelle valeur reçue."""
    REJECTED_INPUTS.labels(route_label(request)).inc()
    details = [
        {
            "champ": ".".join(str(p) for p in err["loc"] if p != "body") or "body",
            "message": translate(err),
            "valeur_recue": err.get("input"),
        }
        for err in exc.errors()
    ]
    return JSONResponse(
        status_code=422,
        content=jsonable_encoder({
            "erreur": "Entrée invalide",
            "details": details,
            "aide": "Corrigez les champs listés puis renvoyez la requête. "
                    "Le format attendu est décrit sur /docs.",
        }),
    )


app.include_router(health.router)
app.include_router(predict.router)
app.include_router(explain.router)
app.include_router(model_card.router)
app.include_router(portfolio.router)
app.include_router(monitoring_router)

# La page React (build) sera servie à la racine ; tant qu'elle n'existe pas, simple message.
if (STATIC_DIR / "index.html").exists():
    app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="frontend")
else:
    @app.get("/", include_in_schema=False)
    def root() -> dict:
        return {"message": "API de risque de crédit. Documentation interactive : /docs"}
