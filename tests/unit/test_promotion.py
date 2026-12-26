"""Tests unitaires de la règle de promotion."""

from src.promotion import decide

RULES = {
    "min_roc_auc": 0.75,
    "min_f1_macro": 0.65,
    "max_latency_p95_ms": 50,
    "max_auc_drop_vs_production": 0.005,
}
GOOD = {"roc_auc": 0.78, "f1_macro": 0.68, "latence_ms_p95": 6.0}


def test_first_model_is_promoted_on_absolute_thresholds():
    decision = decide(GOOD, champion_auc=None, rules=RULES)
    assert decision.promoted
    assert decision.reasons == []


def test_candidate_better_than_production_is_promoted():
    assert decide(GOOD, champion_auc=0.77, rules=RULES).promoted


def test_small_drop_within_tolerance_is_accepted():
    assert decide(GOOD, champion_auc=0.784, rules=RULES).promoted


def test_regression_versus_production_is_refused():
    decision = decide(GOOD, champion_auc=0.79, rules=RULES)
    assert not decision.promoted
    assert len(decision.reasons) == 1
    assert "production" in decision.reasons[0]


def test_weak_model_is_refused_even_without_production():
    weak = {"roc_auc": 0.70, "f1_macro": 0.60, "latence_ms_p95": 80.0}
    decision = decide(weak, champion_auc=None, rules=RULES)
    assert not decision.promoted
    assert {c.name for c in decision.checks if not c.passed} == {"roc_auc", "f1_macro", "latence_ms_p95"}