import Card from "../ui/Card";
import { formatPercent } from "../../utils/format";
import DecisionBadge from "./DecisionBadge";
import ErrorPanel from "./ErrorPanel";
import RiskGauge from "./RiskGauge";

export default function ResultPanel({ loading, result, error }) {
  if (loading) {
    return (
      <Card>
        <div className="animate-pulse space-y-4">
          <div className="h-4 w-1/3 rounded bg-slate-200" />
          <div className="h-32 rounded bg-slate-100" />
          <div className="h-12 rounded bg-slate-100" />
        </div>
      </Card>
    );
  }

  if (error) return <ErrorPanel error={error} />;

  if (!result) {
    return (
      <Card className="text-center">
        <p className="font-medium text-slate-700">Aucune analyse pour l'instant</p>
        <p className="mt-1 text-sm text-slate-500">
          Remplissez le formulaire ou chargez un exemple, puis cliquez sur « Analyser le risque ».
        </p>
      </Card>
    );
  }

  const { accord_si_inferieur_a: approveBelow, refus_si_superieur_ou_egal_a: refuseFrom } = result.seuils;

  return (
    <Card data-testid="result" className="space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="font-semibold text-slate-900">Résultat</h2>
        <span data-testid="model-version" className="rounded bg-slate-100 px-2 py-0.5 font-mono text-xs text-slate-600">
          modèle {result.model_version}
        </span>
      </div>

      <div className="text-center">
        <RiskGauge proba={result.probabilite_defaut} approveBelow={approveBelow} refuseFrom={refuseFrom} />
        <p className="text-xs uppercase tracking-wide text-slate-500">Probabilité de défaut</p>
        <p data-testid="probability" className="text-3xl font-bold text-slate-900">
          {formatPercent(result.probabilite_defaut)}
        </p>
      </div>

      <DecisionBadge decision={result.decision} />

      <dl className="grid grid-cols-2 gap-2 text-sm">
        <dt className="text-slate-500">Classe prédite</dt>
        <dd className="text-right font-medium">{result.libelle}</dd>
        <dt className="text-slate-500">Accord si PD &lt;</dt>
        <dd className="text-right font-medium">{formatPercent(approveBelow, 0)}</dd>
        <dt className="text-slate-500">Refus si PD ≥</dt>
        <dd className="text-right font-medium">{formatPercent(refuseFrom, 0)}</dd>
      </dl>
    </Card>
  );
}