"""Test de bout en bout : un vrai navigateur utilise la page web,
qui appelle l'API, qui interroge le modèle chargé."""

import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx
import pytest
from playwright.sync_api import Page, expect

from tests.conftest import TEST_MODEL_VERSION

ROOT = Path(__file__).resolve().parents[2]
STATIC_INDEX = ROOT / "app" / "static" / "index.html"


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


@pytest.fixture(scope="session")
def live_server(model_dir):
    """Démarre la vraie application (API + page React) avec le modèle de test."""
    if not STATIC_INDEX.exists():
        pytest.fail("Build React absent : lancez `npm run build` dans frontend/ avant les tests E2E.")

    port = _free_port()
    base_url = f"http://127.0.0.1:{port}"
    process = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--port", str(port)],
        cwd=ROOT,
        env={**os.environ, "MODEL_DIR": str(model_dir)},
    )

    # Attend que /health réponde (au plus 15 secondes).
    for _ in range(75):
        try:
            if httpx.get(f"{base_url}/health", timeout=1).status_code == 200:
                break
        except httpx.HTTPError:
            pass
        time.sleep(0.2)
    else:
        process.terminate()
        pytest.fail("Le serveur ne répond pas sur /health.")

    yield base_url

    process.terminate()
    process.wait(timeout=10)


def test_page_loads_and_shows_api_online(page: Page, live_server):
    page.goto(live_server)
    expect(page.get_by_test_id("api-status")).to_contain_text("API en ligne")
    expect(page.get_by_test_id("api-status")).to_contain_text(TEST_MODEL_VERSION)


def test_risky_client_gets_a_visible_prediction(page: Page, live_server):
    page.goto(f"{live_server}/#/analyse")
    page.get_by_test_id("preset-risque").click()
    page.get_by_test_id("submit").click()

    expect(page.get_by_test_id("result")).to_be_visible()
    expect(page.get_by_test_id("probability")).to_contain_text("%")
    expect(page.get_by_test_id("model-version")).to_contain_text(TEST_MODEL_VERSION)
    expect(page.get_by_test_id("decision")).to_have_attribute("data-decision", "REFUS")


def test_reliable_client_is_approved(page: Page, live_server):
    page.goto(f"{live_server}/#/analyse")
    page.get_by_test_id("preset-fiable").click()
    page.get_by_test_id("submit").click()

    expect(page.get_by_test_id("decision")).to_have_attribute("data-decision", "ACCORD")


def test_invalid_input_shows_explicit_error_then_valid_request_succeeds(page: Page, live_server):
    """Scénario du sujet : entrée invalide -> erreur 4xx explicite -> requête valide suivante OK."""
    page.goto(f"{live_server}/#/analyse")

    page.get_by_test_id("send-invalid").click()
    error_panel = page.get_by_test_id("error-panel")
    expect(error_panel).to_be_visible()
    expect(page.get_by_test_id("error-status")).to_have_text("HTTP 422")
    expect(error_panel).to_contain_text("LIMIT_BAL")
    expect(error_panel).to_contain_text("Champ obligatoire")

    page.get_by_test_id("preset-fiable").click()
    page.get_by_test_id("submit").click()
    expect(page.get_by_test_id("result")).to_be_visible()
    expect(error_panel).to_be_hidden()


def test_model_card_page_shows_served_model(page: Page, live_server):
    page.goto(f"{live_server}/#/modele")
    expect(page.get_by_test_id("model-card")).to_contain_text(TEST_MODEL_VERSION)
    expect(page.get_by_test_id("model-card")).to_contain_text("RandomForestClassifier")


def test_dashboard_loads_and_records_analyses(page: Page, live_server):
    """Le tableau de bord s'affiche même sans statistiques, et compte les analyses faites."""
    page.goto(live_server)
    expect(page.get_by_test_id("dashboard")).to_be_visible()
    # Le modèle de test n'a pas de statistiques de portefeuille : message explicite, pas de plantage.
    expect(page.get_by_test_id("portfolio-unavailable")).to_be_visible()
    expect(page.get_by_test_id("activity-count")).to_have_text("0")

    page.get_by_test_id("nav-analysis").click()
    page.get_by_test_id("preset-fiable").click()
    page.get_by_test_id("submit").click()
    expect(page.get_by_test_id("result")).to_be_visible()

    page.get_by_test_id("nav-dashboard").click()
    expect(page.get_by_test_id("activity-count")).to_have_text("1")


def test_risky_client_decision_is_explained(page: Page, live_server):
    """IA explicable : la décision est accompagnée des facteurs SHAP qui l'expliquent."""
    page.goto(f"{live_server}/#/analyse")
    page.get_by_test_id("preset-risque").click()
    page.get_by_test_id("submit").click()

    explanation = page.get_by_test_id("explanation")
    expect(explanation).to_be_visible()
    expect(explanation).to_contain_text("Score de référence")
    expect(page.get_by_test_id("factor")).to_have_count(8)
    # Sur le modèle de test, le retard du dernier mois est le facteur principal.
    expect(page.get_by_test_id("factor").first).to_contain_text("Statut de paiement (dernier mois)")
    expect(page.get_by_test_id("factor").first).to_contain_text("2 mois de retard")
