"""Tests d'intégration des métriques Prometheus."""

from prometheus_client import REGISTRY

from tests.conftest import TEST_MODEL_VERSION


def sample(name, **labels):
    return REGISTRY.get_sample_value(name, labels) or 0.0


def test_metrics_endpoint_exposes_application_metrics(client):
    client.get("/health")
    response = client.get("/metrics")
    assert response.status_code == 200
    body = response.text
    for metric in (
        "credit_api_requests_total",
        "credit_api_request_duration_seconds",
        "credit_api_model_info",
    ):
        assert metric in body


def test_model_version_is_exposed(client):
    assert sample("credit_api_model_info", version=TEST_MODEL_VERSION) == 1.0


def test_rejected_input_is_counted(client):
    before = sample("credit_api_rejected_inputs_total", route="/predict")
    assert client.post("/predict", json={}).status_code == 422
    assert sample("credit_api_rejected_inputs_total", route="/predict") == before + 1


def test_requests_are_counted_by_route_and_status(client, valid_client):
    before = sample("credit_api_requests_total", method="POST", route="/predict", status="200")
    client.post("/predict", json=valid_client)
    after = sample("credit_api_requests_total", method="POST", route="/predict", status="200")
    assert after == before + 1


def test_predictions_are_counted_by_decision(client, valid_client):
    decision = client.post("/predict", json=valid_client).json()["decision"]
    assert sample("credit_api_predictions_total", decision=decision) >= 1


def test_metrics_route_does_not_count_itself(client):
    client.get("/metrics")
    assert sample("credit_api_requests_total", method="GET", route="/metrics", status="200") == 0


def test_rejected_counter_exists_before_any_rejection():
    """La série doit exister à 0 dès le démarrage, pour que l'alerte compte la 1re entrée rejetée."""
    assert REGISTRY.get_sample_value("credit_api_rejected_inputs_total", {"route": "/predict"}) is not None