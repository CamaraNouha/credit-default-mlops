"""Tests unitaires de l'explicabilité SHAP."""

from sklearn.linear_model import LogisticRegression

from app.services.explainer import FEATURE_LABELS, build_explainer
from src.preprocessing import FEATURE_COLUMNS


def test_every_feature_has_a_french_label():
    assert set(FEATURE_LABELS) == set(FEATURE_COLUMNS)


def test_unsupported_architecture_has_no_explainer():
    model = LogisticRegression().fit([[0.0], [1.0]], [0, 1])
    assert build_explainer(model) is None
