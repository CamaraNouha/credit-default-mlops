"""Tests unitaires des métriques."""

import pytest

from src.evaluate import compute_metrics, confusion


def test_perfect_predictions_give_perfect_scores():
    metrics = compute_metrics([0, 0, 1, 1], [0.1, 0.2, 0.8, 0.9])
    assert metrics["f1_macro"] == 1.0
    assert metrics["roc_auc"] == 1.0
    assert metrics["gini"] == 1.0


def test_threshold_changes_predicted_class():
    proba = [0.1, 0.4, 0.6, 0.9]
    y_true = [0, 1, 1, 1]
    strict = confusion(y_true, proba, threshold=0.5)
    loose = confusion(y_true, proba, threshold=0.3)
    assert strict["faux_negatifs"] == 1
    assert loose["faux_negatifs"] == 0


def test_gini_is_derived_from_auc():
    metrics = compute_metrics([0, 1, 0, 1], [0.2, 0.7, 0.6, 0.4])
    assert metrics["gini"] == pytest.approx(2 * metrics["roc_auc"] - 1, abs=1e-3)