"""Tests unitaires des statistiques de portefeuille."""

import pandas as pd
import pytest

from app.services.predictor import decide
from src.portfolio import assign_decisions, build_portfolio

DECISION_CFG = {"threshold": 0.5, "approve_below": 0.35, "refuse_from": 0.60}


@pytest.fixture
def portfolio():
    X = pd.DataFrame({"LIMIT_BAL": [100_000, 50_000, 20_000, 80_000], "AGE": [22, 30, 40, 60]})
    y = [0, 0, 1, 1]
    proba = [0.10, 0.40, 0.70, 0.90]
    return build_portfolio(X, y, proba, DECISION_CFG)


@pytest.mark.parametrize("proba", [0.0, 0.2, 0.349, 0.35, 0.5, 0.599, 0.6, 0.95, 1.0])
def test_portfolio_decisions_match_api_rule(proba):
    """La règle vectorisée doit donner exactement la même décision que l'API."""
    assert assign_decisions([proba], 0.35, 0.60)[0] == decide(proba, 0.35, 0.60)


def test_decision_counts_and_exposure(portfolio):
    by_decision = {d["decision"]: d for d in portfolio["decisions"]}
    assert by_decision["ACCORD"]["n"] == 1
    assert by_decision["ETUDE_MANUELLE"]["n"] == 1
    assert by_decision["REFUS"]["n"] == 2
    assert by_decision["REFUS"]["taux_defaut_observe"] == 1.0
    assert by_decision["REFUS"]["encours"] == 100_000
    assert sum(d["part"] for d in portfolio["decisions"]) == pytest.approx(1.0)


def test_summary_figures(portfolio):
    assert portfolio["n_clients"] == 4
    assert portfolio["taux_defaut_observe"] == 0.5
    assert portfolio["encours_total"] == 250_000


def test_every_client_is_in_exactly_one_risk_class_and_one_histogram_bin(portfolio):
    assert sum(c["n"] for c in portfolio["classes_risque"]) == 4
    assert sum(b["n_defaut"] + b["n_sain"] for b in portfolio["distribution_pd"]) == 4
    assert len(portfolio["distribution_pd"]) == 20


def test_probability_of_one_falls_in_last_class_and_bin():
    X = pd.DataFrame({"LIMIT_BAL": [10_000], "AGE": [30]})
    result = build_portfolio(X, [1], [1.0], DECISION_CFG)
    assert result["classes_risque"][-1]["n"] == 1
    assert result["distribution_pd"][-1]["n_defaut"] == 1


def test_empty_groups_have_no_rate(portfolio):
    by_band = {b["tranche"]: b for b in portfolio["tranches_age"]}
    assert by_band["45-54"]["n"] == 0
    assert by_band["45-54"]["taux_refus"] is None


def test_age_band_refusal_rate(portfolio):
    by_band = {b["tranche"]: b for b in portfolio["tranches_age"]}
    assert by_band["55+"]["taux_refus"] == 1.0
    assert by_band["18-24"]["taux_refus"] == 0.0