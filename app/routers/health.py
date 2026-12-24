from fastapi import APIRouter, Request, Response

from app.schemas import HealthOutput

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthOutput)
def health(request: Request, response: Response) -> HealthOutput:
    bundle = getattr(request.app.state, "bundle", None)
    if bundle is None:
        response.status_code = 503  # Kubernetes n'enverra pas de trafic à ce pod
        return HealthOutput(status="unavailable", model_loaded=False)
    return HealthOutput(status="ok", model_loaded=True, model_version=bundle.version)