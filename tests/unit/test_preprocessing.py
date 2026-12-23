"""Tests unitaires du prétraitement."""

import pandas as pd
import pytest

from src.data import TARGET
from src.preprocessing import (
    FEATURE_COLUMNS,
    add_features,
    clean,
    prepare_training_data,
    preprocess,
)


def make_raw(**overrides) -> pd.DataFrame:
    """Construit un client brut valide ; les arguments remplacent des valeurs."""
    row = {
        "LIMIT_BAL": 100_000, "SEX": 2, "EDUCATION": 2, "MARRIAGE": 1, "AGE": 35,
        "PAY_1": 0, "PAY_2": 0, "PAY_3": 0, "PAY_4": 0, "PAY_5": 0, "PAY_6": 0,
        "BILL_AMT1": 50_000, "BILL_AMT2": 48_000, "BILL_AMT3": 46_000,
        "BILL_AMT4": 44_000, "BILL_AMT5": 42_000, "BILL_AMT6": 40_000,
        "PAY_AMT1": 2_000, "PAY_AMT2": 2_000, "PAY_AMT3": 2_000,
        "PAY_AMT4": 2_000, "PAY_AMT5": 2_000, "PAY_AMT6": 2_000,
    }
    row.update(overrides)
    return pd.DataFrame([row])


# ---------- clean ----------

def test_sex_column_is_dropped():
    assert "SEX" not in clean(make_raw()).columns


@pytest.mark.parametrize("code", [0, 5, 6])
def test_undocumented_education_is_mapped_to_other(code):
    assert clean(make_raw(EDUCATION=code))["EDUCATION"].iloc[0] == 4


@pytest.mark.parametrize("code", [1, 2, 3, 4])
def test_documented_education_is_kept(code):
    assert clean(make_raw(EDUCATION=code))["EDUCATION"].iloc[0] == code


def test_undocumented_marriage_is_mapped_to_other():
    assert clean(make_raw(MARRIAGE=0))["MARRIAGE"].iloc[0] == 3


def test_pay_status_is_clipped_to_observed_range():
    cleaned = clean(make_raw(PAY_1=9, PAY_2=-5))
    assert cleaned["PAY_1"].iloc[0] == 8
    assert cleaned["PAY_2"].iloc[0] == -2


def test_clean_does_not_modify_input():
    raw = make_raw(EDUCATION=0)
    clean(raw)
    assert raw["EDUCATION"].iloc[0] == 0
    assert "SEX" in raw.columns


def test_missing_column_raises_explicit_error():
    raw = make_raw().drop(columns=["AGE"])
    with pytest.raises(ValueError, match="AGE"):
        clean(raw)


# ---------- add_features ----------

def test_delay_features_with_late_payments():
    raw = make_raw(PAY_1=2, PAY_2=0, PAY_3=-1, PAY_4=1, PAY_5=0, PAY_6=-2)
    features = add_features(clean(raw))
    assert features["MAX_RETARD"].iloc[0] == 2
    assert features["NB_MOIS_RETARD"].iloc[0] == 2


def test_delay_features_without_late_payments():
    raw = make_raw(PAY_1=-1, PAY_2=-2, PAY_3=0, PAY_4=0, PAY_5=-1, PAY_6=-2)
    features = add_features(clean(raw))
    assert features["MAX_RETARD"].iloc[0] == 0
    assert features["NB_MOIS_RETARD"].iloc[0] == 0


def test_utilisation_rate():
    features = add_features(clean(make_raw(LIMIT_BAL=200_000, BILL_AMT1=50_000)))
    assert features["TAUX_UTILISATION"].iloc[0] == pytest.approx(0.25)


def test_utilisation_rate_with_zero_limit_does_not_crash():
    features = add_features(clean(make_raw(LIMIT_BAL=0)))
    assert features["TAUX_UTILISATION"].iloc[0] == 0.0


# ---------- preprocess / prepare_training_data ----------

def test_preprocess_returns_columns_in_expected_order():
    assert list(preprocess(make_raw()).columns) == FEATURE_COLUMNS


def test_prepare_training_data_removes_duplicates_and_aligns_target():
    raw = pd.concat(
        [make_raw(), make_raw(), make_raw(AGE=50)], ignore_index=True
    )
    raw[TARGET] = [1, 1, 0]
    X, y = prepare_training_data(raw)
    assert len(X) == len(y) == 2
    assert list(X.index) == list(y.index)


def test_prepare_training_data_requires_target():
    with pytest.raises(ValueError, match=TARGET):
        prepare_training_data(make_raw())