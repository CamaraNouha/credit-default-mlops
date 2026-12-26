"""Tests unitaires de la validation des données avant réentraînement."""

import pytest

from src.data import TARGET
from src.validate_data import main, validate
from tests.conftest import _synthetic_data


@pytest.fixture
def dataset():
    raw, y = _synthetic_data(n=200, seed=3)
    raw.insert(0, "ID", range(1, len(raw) + 1))
    raw["SEX"] = 2
    raw[TARGET] = y
    return raw


def test_valid_dataset_has_no_errors(dataset):
    assert validate(dataset, min_rows=100) == []


def test_missing_column_is_reported(dataset):
    errors = validate(dataset.drop(columns="AGE"), min_rows=100)
    assert errors == ["Colonnes manquantes : ['AGE']"]


def test_too_few_rows_is_reported(dataset):
    assert any("Trop peu de lignes" in e for e in validate(dataset, min_rows=1000))


def test_missing_values_are_reported(dataset):
    dataset.loc[0, "LIMIT_BAL"] = None
    assert any("Valeurs manquantes" in e for e in validate(dataset, min_rows=100))


@pytest.mark.parametrize("column, value, expected", [
    ("ID", 1, "ID en double"),
    (TARGET, 3, "0 ou 1"),
    ("SEX", 9, "SEX"),
    ("AGE", 150, "AGE"),
    ("PAY_1", 12, "Statuts de paiement"),
    ("PAY_AMT1", -5, "Paiements"),
])
def test_out_of_range_values_are_reported(dataset, column, value, expected):
    dataset.loc[1, column] = value
    assert any(expected in e for e in validate(dataset, min_rows=100))


def test_abnormal_default_rate_is_reported(dataset):
    dataset[TARGET] = 1
    assert any("Taux de défaut anormal" in e for e in validate(dataset, min_rows=100))


def test_cli_exit_codes(dataset, tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("MLOPS_ROOT", str(tmp_path))
    path = tmp_path / "data.csv"
    dataset.to_csv(path, index=False)
    assert main(["--data", str(path), "--min-rows", "100"]) == 0
    assert main(["--data", str(path), "--min-rows", "1000"]) == 1
    assert "REFUSÉES" in capsys.readouterr().out