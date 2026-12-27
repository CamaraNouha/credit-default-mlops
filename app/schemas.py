"""Schémas d'entrée / sortie de l'API (validation automatique par Pydantic)."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

PayStatus = Annotated[int, Field(
    ge=-2, le=8,
    description="-2 = aucune consommation, -1 = payé intégralement, "
                "0 = paiement minimum, 1..8 = mois de retard",
)]
BillAmount = Annotated[float, Field(ge=-10_000_000, le=10_000_000,
                                    description="Montant de la facture (NT$, peut être négatif)")]
PayAmount = Annotated[float, Field(ge=0, le=10_000_000,
                                   description="Montant remboursé (NT$)")]

EXAMPLE_CLIENT = {
    "LIMIT_BAL": 50000, "EDUCATION": 2, "MARRIAGE": 1, "AGE": 28,
    "PAY_1": 2, "PAY_2": 2, "PAY_3": 2, "PAY_4": 0, "PAY_5": 0, "PAY_6": 0,
    "BILL_AMT1": 48000, "BILL_AMT2": 47000, "BILL_AMT3": 46000,
    "BILL_AMT4": 45000, "BILL_AMT5": 44000, "BILL_AMT6": 43000,
    "PAY_AMT1": 0, "PAY_AMT2": 0, "PAY_AMT3": 1000,
    "PAY_AMT4": 1500, "PAY_AMT5": 1500, "PAY_AMT6": 1500,
}


class ClientInput(BaseModel):
    """Profil et historique d'un client (6 derniers mois, du plus récent au plus ancien)."""

    # extra="forbid" : un champ inconnu (faute de frappe, SEX...) est refusé explicitement.
    model_config = ConfigDict(extra="forbid", json_schema_extra={"example": EXAMPLE_CLIENT})

    LIMIT_BAL: float = Field(gt=0, le=10_000_000, description="Plafond de crédit (NT$)")
    EDUCATION: int = Field(ge=1, le=4, description="1=master/doctorat, 2=université, 3=lycée, 4=autre")
    MARRIAGE: int = Field(ge=1, le=3, description="1=marié, 2=célibataire, 3=autre")
    AGE: int = Field(ge=18, le=100, description="Âge en années")

    PAY_1: PayStatus
    PAY_2: PayStatus
    PAY_3: PayStatus
    PAY_4: PayStatus
    PAY_5: PayStatus
    PAY_6: PayStatus

    BILL_AMT1: BillAmount
    BILL_AMT2: BillAmount
    BILL_AMT3: BillAmount
    BILL_AMT4: BillAmount
    BILL_AMT5: BillAmount
    BILL_AMT6: BillAmount

    PAY_AMT1: PayAmount
    PAY_AMT2: PayAmount
    PAY_AMT3: PayAmount
    PAY_AMT4: PayAmount
    PAY_AMT5: PayAmount
    PAY_AMT6: PayAmount


Decision = Literal["ACCORD", "ETUDE_MANUELLE", "REFUS"]


class PredictionOutput(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    model_version: str
    probabilite_defaut: float = Field(description="Probabilité de défaut (0 à 1)")
    prediction: int = Field(description="1 = défaut probable, 0 = pas de défaut")
    libelle: str
    decision: Decision
    seuils: dict[str, float]


class HealthOutput(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    status: Literal["ok", "unavailable"]
    model_loaded: bool
    model_version: str | None = None


class Factor(BaseModel):
    variable: str
    libelle: str
    valeur: float = Field(description="Valeur de la variable pour ce client")
    contribution: float = Field(description="Effet sur la probabilité de défaut (+ augmente, - diminue)")


class ExplanationOutput(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    model_version: str
    probabilite_defaut: float
    score_reference: float = Field(description="Score moyen du modèle, avant prise en compte du client")
    facteurs: list[Factor] = Field(description="Variables les plus influentes, de la plus forte à la plus faible")
    autres_facteurs: float = Field(description="Somme des contributions des autres variables")
    methode: str
