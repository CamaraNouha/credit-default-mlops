"""Tests unitaires du découpage train / validation / test par identifiant client."""

import pandas as pd

from src.train import split_by_id


def test_split_is_stable_across_dataset_versions():
    small = split_by_id(pd.Series(range(1, 2001)), 0.15, 0.15)
    large = split_by_id(pd.Series(range(1, 3001)), 0.15, 0.15)
    # Un client garde la même affectation quand on ajoute de nouveaux clients (D1 -> D2).
    assert (large.iloc[:2000].values == small.values).all()


def test_split_proportions_are_respected():
    split = split_by_id(pd.Series(range(1, 10001)), 0.15, 0.15)
    shares = split.value_counts(normalize=True)
    assert abs(shares["test"] - 0.15) < 0.02
    assert abs(shares["val"] - 0.15) < 0.02
    assert abs(shares["train"] - 0.70) < 0.02