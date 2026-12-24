"""Traduction en français des erreurs de validation Pydantic."""

MESSAGES = {
    "missing": "Champ obligatoire",
    "greater_than_equal": "Doit être supérieur ou égal à {ge}",
    "greater_than": "Doit être strictement supérieur à {gt}",
    "less_than_equal": "Doit être inférieur ou égal à {le}",
    "less_than": "Doit être strictement inférieur à {lt}",
    "int_parsing": "Doit être un nombre entier",
    "int_type": "Doit être un nombre entier",
    "int_from_float": "Doit être un nombre entier (sans décimales)",
    "float_parsing": "Doit être un nombre",
    "float_type": "Doit être un nombre",
    "extra_forbidden": "Champ inconnu : il n'est pas accepté par l'API",
    "json_invalid": "Le corps de la requête n'est pas un JSON valide",
    "model_attributes_type": "Le corps de la requête doit être un objet JSON",
}


def _clean(value):
    """Affiche 0 plutôt que 0.0 pour les bornes entières."""
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return value


def translate(error: dict) -> str:
    """Message en français si le type d'erreur est connu, sinon le message d'origine."""
    template = MESSAGES.get(error.get("type"))
    if template is None:
        return error.get("msg", "Valeur invalide")
    context = {key: _clean(value) for key, value in error.get("ctx", {}).items()}
    try:
        return template.format(**context)
    except (KeyError, IndexError):
        return error.get("msg", "Valeur invalide")