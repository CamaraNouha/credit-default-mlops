"""Analyse exploratoire du dataset : chiffres et figures pour le rapport.

Usage (depuis la racine du projet, venv activé) :
    python -m scripts.explore_data
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # génère les images sans ouvrir de fenêtre
import matplotlib.pyplot as plt  # noqa: E402

from src.data import TARGET, load_raw  # noqa: E402

FIG_DIR = Path("docs/figures")

PAY_STATUS_COLS = [f"PAY_{i}" for i in range(1, 7)]
BILL_COLS = [f"BILL_AMT{i}" for i in range(1, 7)]
PAY_AMT_COLS = [f"PAY_AMT{i}" for i in range(1, 7)]

DOCUMENTED = {
    "EDUCATION": {1, 2, 3, 4},  # 1=master/doctorat, 2=université, 3=lycée, 4=autre
    "MARRIAGE": {1, 2, 3},      # 1=marié, 2=célibataire, 3=autre
}


def section(title: str) -> None:
    print(f"\n{'=' * 70}\n{title}\n{'=' * 70}")


def save(fig, name: str) -> None:
    fig.tight_layout()
    path = FIG_DIR / name
    fig.savefig(path, dpi=150)
    plt.close(fig)
    print(f"  -> figure enregistrée : {path}")


def main() -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    df = load_raw()

    section("1. Dimensions")
    print(f"Lignes : {len(df)} | Colonnes : {df.shape[1]} (dont la cible '{TARGET}')")

    section("2. Qualité des données")
    print(f"Valeurs manquantes : {int(df.isna().sum().sum())}")
    print(f"Lignes dupliquées  : {int(df.duplicated().sum())}")

    section("3. Distribution de la cible")
    counts = df[TARGET].value_counts().sort_index()
    for label, n in counts.items():
        name = "défaut" if label == 1 else "pas de défaut"
        print(f"  {label} ({name}) : {n} ({n / len(df):.1%})")

    section("4. Variables catégorielles (valeurs non documentées)")
    for col, allowed in DOCUMENTED.items():
        vc = df[col].value_counts().sort_index()
        print(f"\n{col} : {vc.to_dict()}")
        undocumented = vc[~vc.index.isin(allowed)]
        print(f"  Non documentées : {undocumented.to_dict()} "
              f"-> {int(undocumented.sum())} lignes")

    section("5. Statuts de paiement PAY_1 ... PAY_6")
    print("(-2, 0 = non documentés ; -1 = payé à temps ; 1..9 = mois de retard)")
    for col in PAY_STATUS_COLS:
        print(f"  {col} : {df[col].value_counts().sort_index().to_dict()}")

    section("6. Variables numériques")
    num_cols = ["LIMIT_BAL", "AGE"] + BILL_COLS + PAY_AMT_COLS
    print(df[num_cols].describe().T[["min", "50%", "mean", "max"]].round(0))
    neg_bills = int((df[BILL_COLS] < 0).any(axis=1).sum())
    print(f"\nClients avec au moins une facture négative (crédit en leur faveur) : {neg_bills}")

    section("7. Taux de défaut selon le statut du dernier mois (PAY_1)")
    print(df.groupby("PAY_1")[TARGET].agg(effectif="count", taux_defaut="mean").round(3))

    section("8. Corrélation avec la cible (top 10, en valeur absolue)")
    corr = df.corr(numeric_only=True)[TARGET].drop(TARGET)
    top = corr.reindex(corr.abs().sort_values(ascending=False).index).head(10)
    print(top.round(3))

    section("9. Figures pour le rapport")

    # Figure 1 : distribution de la cible
    fig, ax = plt.subplots(figsize=(5, 4))
    bars = ax.bar(["Pas de défaut (0)", "Défaut (1)"], counts.values,
                  color=["#4C72B0", "#C44E52"])
    ax.bar_label(bars, labels=[f"{n}\n({n / len(df):.1%})" for n in counts.values])
    ax.set_ylabel("Nombre de clients")
    ax.set_title("Distribution de la cible")
    ax.set_ylim(0, counts.max() * 1.15)
    save(fig, "01_distribution_cible.png")

    # Figure 2 : taux de défaut selon PAY_1
    rate = df.groupby("PAY_1")[TARGET].mean()
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.bar(rate.index.astype(str), rate.values, color="#C44E52")
    ax.set_xlabel("PAY_1 (statut de paiement du dernier mois)")
    ax.set_ylabel("Taux de défaut")
    ax.set_title("Taux de défaut selon le retard du dernier mois")
    save(fig, "02_taux_defaut_par_pay1.png")

    # Figure 3 : plafond de crédit selon la cible
    fig, ax = plt.subplots(figsize=(7, 4))
    for label, color in [(0, "#4C72B0"), (1, "#C44E52")]:
        ax.hist(df.loc[df[TARGET] == label, "LIMIT_BAL"], bins=50, alpha=0.6,
                density=True, color=color, label="Défaut" if label else "Pas de défaut")
    ax.set_xlabel("LIMIT_BAL (plafond de crédit, NT$)")
    ax.set_ylabel("Densité")
    ax.set_title("Plafond de crédit selon la cible")
    ax.legend()
    save(fig, "03_limit_bal_par_cible.png")

    # Figure 4 : corrélations avec la cible
    fig, ax = plt.subplots(figsize=(6, 5))
    top_sorted = top.sort_values()
    ax.barh(top_sorted.index, top_sorted.values,
            color=["#C44E52" if v > 0 else "#4C72B0" for v in top_sorted.values])
    ax.set_xlabel("Corrélation avec le défaut")
    ax.set_title("Top 10 des corrélations avec la cible")
    save(fig, "04_correlations_cible.png")


if __name__ == "__main__":
    main()