"""Tests d'intégration de la route /portfolio."""


def test_portfolio_returns_404_when_model_has_no_statistics(client):
    # Le modèle de test de conftest.py n'a pas de statistiques de portefeuille.
    response = client.get("/portfolio")
    assert response.status_code == 404
    assert "réentraînez" in response.json()["detail"]


def test_portfolio_returns_503_without_model(client_without_model):
    assert client_without_model.get("/portfolio").status_code == 503