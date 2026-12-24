"""Tests unitaires de la règle de décision en 3 zones."""

import pytest

from app.services.predictor import decide


@pytest.mark.parametrize("proba, expected", [
    (0.00, "ACCORD"),
    (0.349, "ACCORD"),
    (0.35, "ETUDE_MANUELLE"),   # borne incluse dans l'étude manuelle
    (0.599, "ETUDE_MANUELLE"),
    (0.60, "REFUS"),            # borne incluse dans le refus
    (1.00, "REFUS"),
])
def test_decision_zones(proba, expected):
    assert decide(proba, approve_below=0.35, refuse_from=0.60) == expected