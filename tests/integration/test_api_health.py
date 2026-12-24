"""Tests d'intégration : route /health et comportement sans modèle."""

from tests.conftest import TEST_MODEL_VERSION


def test_health_ok_when_model_is_loaded(client):
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["model_loaded"] is True
    assert body["model_version"] == TEST_MODEL_VERSION


def test_health_returns_503_without_model(client_without_model):
    response = client_without_model.get("/health")
    assert response.status_code == 503
    assert response.json()["model_loaded"] is False


def test_predict_returns_503_without_model(client_without_model, valid_client):
    response = client_without_model.post("/predict", json=valid_client)
    assert response.status_code == 503


def test_root_responds(client):
    assert client.get("/").status_code == 200