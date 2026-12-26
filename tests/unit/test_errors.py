"""Tests de la traduction des erreurs de validation."""

from app.errors import translate


def test_known_error_is_translated_with_its_limit():
    error = {"type": "greater_than_equal", "msg": "Input should be >= 18", "ctx": {"ge": 18}}
    assert translate(error) == "Doit être supérieur ou égal à 18"


def test_missing_field_is_translated():
    assert translate({"type": "missing", "msg": "Field required"}) == "Champ obligatoire"


def test_unknown_error_keeps_original_message():
    assert translate({"type": "nouveau_type", "msg": "Original"}) == "Original"


def test_template_without_context_falls_back_to_original_message():
    assert translate({"type": "less_than_equal", "msg": "Original"}) == "Original"


def test_integer_float_limit_is_displayed_without_decimals():
    error = {"type": "greater_than_equal", "msg": "x", "ctx": {"ge": 0.0}}
    assert translate(error) == "Doit être supérieur ou égal à 0"