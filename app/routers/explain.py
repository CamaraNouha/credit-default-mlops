from fastapi import APIRouter, Depends, HTTPException, Request

from app.model_loader import ModelBundle, get_bundle
from app.schemas import ClientInput, ExplanationOutput
from app.services.explainer import explain_client

router = APIRouter(tags=["explicabilité"])


def get_explainer(request: Request):
    explainer = getattr(request.app.state, "explainer", None)
    if explainer is None:
        raise HTTPException(status_code=503, detail="Explication indisponible pour ce modèle.")
    return explainer


@router.post("/explain", response_model=ExplanationOutput)
def explain(
    client: ClientInput,
    bundle: ModelBundle = Depends(get_bundle),
    explainer=Depends(get_explainer),
) -> dict:
    """Probabilité de défaut et facteurs qui l'expliquent (SHAP)."""
    return explain_client(bundle, explainer, client.model_dump())
