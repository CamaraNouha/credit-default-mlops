"""Tests unitaires du chargement des données."""

import pandas as pd
import pytest

from src.data import TARGET, load_raw


def test_load_raw_csv_renames_columns_and_drops_id(tmp_path):
    path = tmp_path / "data.csv"
    pd.DataFrame({
        "ID": [1], "PAY_0": [2], "AGE": [30], "default payment next month": [1],
    }).to_csv(path, index=False)

    df = load_raw(path)

    assert "ID" not in df.columns
    assert "PAY_1" in df.columns and "PAY_0" not in df.columns
    assert TARGET in df.columns


def test_load_raw_missing_file_gives_helpful_error(tmp_path):
    with pytest.raises(FileNotFoundError, match="introuvable"):
        load_raw(tmp_path / "absent.xls")




def test_load_raw_can_keep_id_for_stable_split(tmp_path):
    path = tmp_path / "data.csv"
    pd.DataFrame({"ID": [7], "PAY_0": [0], "default payment next month": [0]}).to_csv(path, index=False)

    assert load_raw(path, keep_id=True)["ID"].tolist() == [7]