"""Catalogue des architectures supportées (partagé par train et compare_models)."""

from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier


def _logistic(params: dict, seed: int):
    # La régression logistique est sensible à l'échelle des variables : on standardise.
    return make_pipeline(StandardScaler(), LogisticRegression(**params, random_state=seed))


MODEL_REGISTRY = {
    "LogisticRegression": _logistic,
    "DecisionTreeClassifier": lambda p, s: DecisionTreeClassifier(**p, random_state=s),
    "RandomForestClassifier": lambda p, s: RandomForestClassifier(**p, random_state=s, n_jobs=-1),
    "HistGradientBoostingClassifier": lambda p, s: HistGradientBoostingClassifier(**p, random_state=s),
}


def build_model(architecture: str, params: dict | None, seed: int):
    """Construit un modèle à partir de son nom et de ses hyperparamètres."""
    try:
        factory = MODEL_REGISTRY[architecture]
    except KeyError:
        raise ValueError(
            f"Architecture non supportée : {architecture}. "
            f"Choix possibles : {sorted(MODEL_REGISTRY)}"
        ) from None
    return factory(params or {}, seed)


def for_serving(model):
    """Prépare le modèle pour le service : pas de parallélisme (1 requête = 1 client)."""
    if "n_jobs" in model.get_params():
        model.set_params(n_jobs=1)
    return model