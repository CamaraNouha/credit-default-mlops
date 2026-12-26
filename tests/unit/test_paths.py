"""Tests de la protection contre le path traversal."""

import pytest

from src.paths import safe_path


@pytest.fixture
def root(tmp_path, monkeypatch):
    monkeypatch.setenv("MLOPS_ROOT", str(tmp_path))
    return tmp_path


def test_relative_path_inside_root_is_accepted(root):
    assert safe_path("data/raw/file.csv") == (root / "data/raw/file.csv").resolve()


def test_absolute_path_inside_root_is_accepted(root):
    target = root / "models"
    assert safe_path(target) == target.resolve()


@pytest.mark.parametrize("attack", ["../secret.txt", "data/../../secret.txt"])
def test_traversal_outside_root_is_refused(root, attack):
    with pytest.raises(ValueError, match="Chemin refusé"):
        safe_path(attack)


def test_absolute_path_outside_root_is_refused(root, tmp_path_factory):
    outside = tmp_path_factory.mktemp("ailleurs") / "file.csv"
    with pytest.raises(ValueError, match="Chemin refusé"):
        safe_path(outside)