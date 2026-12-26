"""Tests d'intégration de la route /model-card."""

from tests.conftest import TEST_MODEL_VERSION


def test_model_card_describes_loaded_model(client):
    response = client.get("/model-card")
    assert response.status_code == 200
    card = response.json()
    assert card["model_version"] == TEST_MODEL_VERSION
    assert card["architecture"] == "RandomForestClassifier"
    assert card["n_features"] > 0


def test_model_card_version_matches_predict(client, valid_client):
    card_version = client.get("/model-card").json()["model_version"]
    predicted_version = client.post("/predict", json=valid_client).json()["model_version"]
    assert card_version == predicted_version


def test_model_card_returns_503_without_model(client_without_model):
    assert client_without_model.get("/model-card").status_code == 503