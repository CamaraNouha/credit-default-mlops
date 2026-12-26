"""Tests d'intégration entre l'API et le modèle chargé."""

import pytest

from tests.conftest import TEST_MODEL_VERSION


def test_valid_input_returns_prediction_with_model_version(client, valid_client):
    response = client.post("/predict", json=valid_client)
    assert response.status_code == 200
    body = response.json()
    assert body["model_version"] == TEST_MODEL_VERSION
    assert 0.0 <= body["probabilite_defaut"] <= 1.0
    assert body["prediction"] in (0, 1)
    assert body["decision"] in ("ACCORD", "ETUDE_MANUELLE", "REFUS")


def test_model_version_matches_health(client, valid_client):
    predicted = client.post("/predict", json=valid_client).json()["model_version"]
    served = client.get("/health").json()["model_version"]
    assert predicted == served


def test_late_payer_is_predicted_as_default(client, valid_client):
    risky = {**valid_client, "PAY_1": 3, "PAY_2": 2, "PAY_3": 2}
    body = client.post("/predict", json=risky).json()
    assert body["prediction"] == 1
    assert body["libelle"] == "Défaut probable"


def test_empty_object_returns_explicit_422(client):
    response = client.post("/predict", json={})
    assert response.status_code == 422
    body = response.json()
    assert body["erreur"] == "Entrée invalide"
    assert "aide" in body
    assert "LIMIT_BAL" in {d["champ"] for d in body["details"]}
    assert any(d["message"] == "Champ obligatoire" for d in body["details"])


def test_missing_body_returns_422(client):
    assert client.post("/predict").status_code == 422


@pytest.mark.parametrize("field, bad_value", [
    ("AGE", 10),
    ("AGE", "abc"),
    ("EDUCATION", 7),
    ("MARRIAGE", 0),
    ("LIMIT_BAL", 0),
    ("PAY_1", 9),
    ("PAY_AMT1", -500),
])
def test_out_of_range_value_returns_422_naming_the_field(client, valid_client, field, bad_value):
    response = client.post("/predict", json={**valid_client, field: bad_value})
    assert response.status_code == 422
    assert field in {d["champ"] for d in response.json()["details"]}


def test_unknown_field_is_rejected(client, valid_client):
    response = client.post("/predict", json={**valid_client, "SEX": 1})
    assert response.status_code == 422
    assert "SEX" in {d["champ"] for d in response.json()["details"]}


def test_valid_request_succeeds_after_invalid_one(client, valid_client):
    """Scénario du sujet : une erreur ne casse pas le service."""
    assert client.post("/predict", json={}).status_code == 422
    assert client.post("/predict", json=valid_client).status_code == 200