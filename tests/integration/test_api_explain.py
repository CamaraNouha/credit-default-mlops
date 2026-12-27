"""Tests d'intégration de l'explication SHAP (POST /explain)."""

import pytest


def test_explain_returns_ranked_factors(client, valid_client):
    response = client.post("/explain", json=valid_client)
    assert response.status_code == 200
    body = response.json()
    assert body["methode"].startswith("SHAP")
    factors = body["facteurs"]
    assert len(factors) == 8
    impacts = [abs(f["contribution"]) for f in factors]
    assert impacts == sorted(impacts, reverse=True)
    assert all(f["libelle"] for f in factors)


def test_contributions_add_up_to_the_probability(client, valid_client):
    body = client.post("/explain", json=valid_client).json()
    total = body["score_reference"] + sum(f["contribution"] for f in body["facteurs"]) + body["autres_facteurs"]
    assert total == pytest.approx(body["probabilite_defaut"], abs=1e-3)


def test_explain_matches_predict(client, valid_client):
    prediction = client.post("/predict", json=valid_client).json()
    explanation = client.post("/explain", json=valid_client).json()
    assert explanation["probabilite_defaut"] == prediction["probabilite_defaut"]
    assert explanation["model_version"] == prediction["model_version"]


def test_late_payment_pushes_risk_up(client, valid_client):
    """Sur le modèle de test, un retard le dernier mois est la cause principale du défaut."""
    risky = {**valid_client, "PAY_1": 3}
    factors = client.post("/explain", json=risky).json()["facteurs"]
    pay_1 = next(f for f in factors if f["variable"] == "PAY_1")
    assert pay_1["contribution"] > 0
    assert pay_1["valeur"] == 3


def test_invalid_input_is_rejected(client, valid_client):
    assert client.post("/explain", json={**valid_client, "AGE": 12}).status_code == 422


def test_explain_without_model_returns_503(client_without_model, valid_client):
    assert client_without_model.post("/explain", json=valid_client).status_code == 503


def test_explain_unavailable_for_unsupported_architecture(client, valid_client):
    client.app.state.explainer = None  # ex. régression logistique : pas de TreeExplainer
    assert client.post("/explain", json=valid_client).status_code == 503
