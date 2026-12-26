"""Statistiques de portefeuille du modèle en service (alimentent le tableau de bord)."""

from fastapi import APIRouter, Depends, HTTPException

from app.model_loader import ModelBundle, get_bundle

router = APIRouter(tags=["model"])


@router.get("/portfolio")
def portfolio(bundle: ModelBundle = Depends(get_bundle)) -> dict:
    stats = bundle.metadata.get("portfolio")
    if stats is None:
        raise HTTPException(
            status_code=404,
            detail="Statistiques de portefeuille absentes de ce modèle : réentraînez-le avec la version actuelle de src.train.",
        )
    return {"model_version": bundle.version, **stats}