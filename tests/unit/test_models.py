"""Tests unitaires du catalogue de modèles."""

import pytest

from src.models import MODEL_REGISTRY, build_model, for_serving


@pytest.mark.parametrize("architecture", sorted(MODEL_REGISTRY))
def test_every_registered_architecture_can_be_built(architecture):
    model = build_model(architecture, {}, seed=0)
    assert hasattr(model, "predict_proba")


def test_unknown_architecture_raises_explicit_error():
    with pytest.raises(ValueError, match="non supportée"):
        build_model("SVM", {}, seed=0)


def test_for_serving_disables_parallelism():
    model = build_model("RandomForestClassifier", {"n_estimators": 5}, seed=0)
    assert for_serving(model).get_params()["n_jobs"] == 1