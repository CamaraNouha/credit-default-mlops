"""Règle de promotion : un modèle candidat ne remplace la version en service que s'il passe
TOUS les contrôles définis à l'avance dans configs/promotion.yaml."""

from dataclasses import dataclass, field
from pathlib import Path

import yaml


@dataclass
class Check:
    name: str
    value: float | None
    threshold: float | None
    passed: bool
    detail: str


@dataclass
class Decision:
    promoted: bool
    checks: list[Check] = field(default_factory=list)

    @property
    def reasons(self) -> list[str]:
        """Motifs de refus (vide si le candidat est promu)."""
        return [c.detail for c in self.checks if not c.passed]


def load_rules(path: Path) -> dict:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def _at_least(name: str, value: float, minimum: float) -> Check:
    ok = value >= minimum
    return Check(name, value, minimum, ok, f"{name} = {value:.4f} ({'>=' if ok else '<'} {minimum})")


def decide(candidate: dict, champion_auc: float | None, rules: dict) -> Decision:
    """Applique la règle de promotion.

    candidate    : métriques de test du candidat (roc_auc, f1_macro) et latence_ms_p95
    champion_auc : AUC de la version en service, mesurée sur LE MÊME jeu de test que le
                   candidat (None s'il n'y a encore aucune version en service)
    """
    checks = [
        _at_least("roc_auc", candidate["roc_auc"], rules["min_roc_auc"]),
        _at_least("f1_macro", candidate["f1_macro"], rules["min_f1_macro"]),
    ]

    latency = candidate["latence_ms_p95"]
    max_latency = rules["max_latency_p95_ms"]
    checks.append(Check(
        "latence_ms_p95", latency, max_latency, latency <= max_latency,
        f"latence p95 = {latency:.1f} ms ({'<=' if latency <= max_latency else '>'} {max_latency} ms)",
    ))

    if champion_auc is None:
        checks.append(Check("vs_production", None, None, True, "aucune version en service : pas de comparaison"))
    else:
        minimum = round(champion_auc - rules["max_auc_drop_vs_production"], 4)
        ok = candidate["roc_auc"] >= minimum
        checks.append(Check(
            "vs_production", candidate["roc_auc"], minimum, ok,
            f"AUC candidat {candidate['roc_auc']:.4f} vs production {champion_auc:.4f} "
            f"sur le même test ({'>=' if ok else '<'} {minimum})",
        ))

    return Decision(promoted=all(c.passed for c in checks), checks=checks)