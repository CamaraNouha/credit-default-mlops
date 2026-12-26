import { useEffect, useState } from "react";
import { api } from "../api/client";
import AgeBandChart from "../components/dashboard/AgeBandChart";
import AnalystActivity from "../components/dashboard/AnalystActivity";
import DecisionBreakdown from "../components/dashboard/DecisionBreakdown";
import KpiCard from "../components/dashboard/KpiCard";
import RiskClassChart from "../components/dashboard/RiskClassChart";
import ScoreDistributionChart from "../components/dashboard/ScoreDistributionChart";
import Card from "../components/ui/Card";
import { formatAmount, formatDateTime, formatMillions, formatNumber, formatPercent } from "../utils/format";

export default function DashboardPage() {
  const [portfolio, setPortfolio] = useState(null);
  const [card, setCard] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    api.portfolio().then(setPortfolio).catch(setError);
    api.modelCard().then(setCard).catch(() => setCard(null));
  }, []);

  const decisionCfg = card?.decision ?? { approve_below: 0.35, refuse_from: 0.6 };
  const accord = portfolio?.decisions.find((d) => d.decision === "ACCORD");
  const testMetrics = card?.metrics?.test;

  return (
    <div className="space-y-6" data-testid="dashboard">
      <section className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Tableau de bord du risque de crédit</h1>
          <p className="text-sm text-slate-500">
            {portfolio
              ? `Portefeuille de référence : ${formatAmount(portfolio.n_clients)} clients non vus à l'entraînement.`
              : "Vue d'ensemble du portefeuille et de l'activité."}
          </p>
        </div>
        {card && (
          <div className="rounded-xl border border-slate-200 bg-white px-4 py-2 text-right text-xs text-slate-500">
            <p>
              Modèle <span className="font-mono font-semibold text-slate-800">{card.model_version}</span> ·{" "}
              {card.architecture} · {card.config}
            </p>
            <p>Entraîné le {formatDateTime(card.trained_at)}</p>
          </div>
        )}
      </section>

      {error && (
        <Card className="border-amber-200 bg-amber-50" data-testid="portfolio-unavailable">
          <p className="font-medium text-amber-900">Statistiques de portefeuille indisponibles</p>
          <p className="text-sm text-amber-800">{error.message}</p>
        </Card>
      )}

      {portfolio && (
        <>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-5">
            <KpiCard testId="kpi-clients" label="Clients du portefeuille" value={formatAmount(portfolio.n_clients)}
              hint="Jeu de test indépendant" />
            <KpiCard label="Encours autorisé" value={`${formatMillions(portfolio.encours_total)} NT$`}
              hint={`Plafond moyen : ${formatAmount(portfolio.plafond_moyen)} NT$`} accent="bg-sky-500" />
            <KpiCard label="Défaut observé" value={formatPercent(portfolio.taux_defaut_observe)}
              hint="Clients réellement en défaut" accent="bg-red-500" />
            <KpiCard label="Accord automatique" value={formatPercent(accord?.part)}
              hint={`Défaut observé parmi eux : ${formatPercent(accord?.taux_defaut_observe)}`} accent="bg-emerald-500" />
            <KpiCard label="Pouvoir discriminant" value={`Gini ${formatNumber(testMetrics?.gini, 2)}`}
              hint={`AUC ${formatNumber(testMetrics?.roc_auc, 3)}`} accent="bg-violet-500" />
          </div>

          <div className="grid gap-6 xl:grid-cols-2">
            <DecisionBreakdown decisions={portfolio.decisions} />
            <ScoreDistributionChart histogram={portfolio.distribution_pd}
              approveBelow={decisionCfg.approve_below} refuseFrom={decisionCfg.refuse_from} />
          </div>

          <div className="grid gap-6 xl:grid-cols-2">
            <RiskClassChart classes={portfolio.classes_risque} />
            <AgeBandChart bands={portfolio.tranches_age} />
          </div>
        </>
      )}

      <AnalystActivity />
    </div>
  );
}