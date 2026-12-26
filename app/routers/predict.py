from fastapi import APIRouter, Depends

from app.model_loader import ModelBundle, get_bundle
from app.schemas import ClientInput, PredictionOutput
from app.services.predictor import predict_client

router = APIRouter(tags=["prediction"])


@router.post("/predict", response_model=PredictionOutput)
def predict(client: ClientInput, bundle: ModelBundle = Depends(get_bundle)) -> dict:
    return predict_client(bundle, client.model_dump())