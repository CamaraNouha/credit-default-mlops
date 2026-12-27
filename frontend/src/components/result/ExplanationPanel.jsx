import { EDUCATION_OPTIONS, MARRIAGE_OPTIONS, PAY_STATUS_OPTIONS } from "../../data/fields";
import { formatAmount, formatPercent } from "../../utils/format";
import Card from "../ui/Card";

const label = (options, value) => options.find((o) => o.value === value)?.label ?? value;

// Valeur de la variable, écrite comme un conseiller la lirait.
export function formatFactorValue(variable, value) {
  if (variable.startsWith("PAY_AMT") || variable.startsWith("BILL_AMT") || variable === "LIMIT_BAL") {
    return `${formatAmount(value)} NT$`;
  }
  if (variable.startsWith("PAY_")) return label(PAY_STATUS_OPTIONS, value);
  if (variable === "EDUCATION") return label(EDUCATION_OPTIONS, value);
  if (variable === "MARRIAGE") return label(MARRIAGE_OPTIONS, value);
  if (variable === "AGE") return `${value} ans`;
  if (variable === "TAUX_UTILISATION") return formatPercent(value, 0);
  if (variable === "MAX_RETARD") return `${value} mois`;
  if (variable === "NB_MOIS_RETARD") return `${value} mois sur 6`;
  return String(value);
}

// Contribution en points de pourcentage, avec son signe : +12,3 pts / -4,1 pts.
export function formatPoints(contribution) {
  const points = (contribution * 100).toLocaleString("fr-FR", {
    minimumFractionDigits: 1,
    maximumFractionDigits: 1,
    signDisplay: "always",
  });
  return `${points} pts`;
}

export default function ExplanationPanel({ explanation }) {
  if (!explanation) {
    return (
      <Card>
        <div className="animate-pulse space-y-3">
          <div className="h-4 w-1/2 rounded bg-slate-200" />
          <div className="h-24 rounded bg-slate-100" />
        </div>
      </Card>
    );
  }

  if (explanation.indisponible) {
    return (
      <Card data-testid="explanation-unavailable">
        <h2 className="font-semibold text-slate-900">Pourquoi ce score ?</h2>
        <p className="mt-2 text-sm text-slate-500">Explication indisponible pour ce modèle.</p>
      </Card>
    );
  }

  const factors = explanation.facteurs;
  const max = Math.max(...factors.map((f) => Math.abs(f.contribution)), 1e-9);

  return (
    <Card data-testid="explanation" className="space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="font-semibold text-slate-900">Pourquoi ce score ?</h2>
        <span className="rounded bg-violet-50 px-2 py-0.5 text-xs font-medium text-violet-700">SHAP</span>
      </div>

      <p className="text-sm text-slate-600">
        Score de référence du modèle <strong>{formatPercent(explanation.score_reference)}</strong>
        {" → "}ce client <strong>{formatPercent(explanation.probabilite_defaut)}</strong>
        <span className="block text-xs text-slate-400">
          Référence : score moyen du modèle sur ses données d'entraînement, avant de regarder ce client.
        </span>
      </p>

      <ul className="grid gap-x-8 gap-y-3 sm:grid-cols-2">
        {factors.map((f) => {
          const up = f.contribution > 0;
          const width = `${(Math.abs(f.contribution) / max) * 50}%`;
          return (
            <li key={f.variable} data-testid="factor" className="text-xs">
              <div className="flex justify-between gap-2">
                <span className="font-medium text-slate-700">{f.libelle}</span>
                <span className={`shrink-0 font-semibold ${up ? "text-red-600" : "text-emerald-600"}`}>
                  {formatPoints(f.contribution)}
                </span>
              </div>
              <div className="relative mt-1 h-2 rounded bg-slate-100">
                <span className="absolute inset-y-0 left-1/2 w-px bg-slate-300" />
                <span
                  className={`absolute inset-y-0 rounded ${up ? "left-1/2 bg-red-500" : "right-1/2 bg-emerald-500"}`}
                  style={{ width }}
                />
              </div>
              <p className="mt-0.5 text-slate-500">{formatFactorValue(f.variable, f.valeur)}</p>
            </li>
          );
        })}
      </ul>

      <p className="border-t border-slate-100 pt-3 text-xs text-slate-500">
        Autres variables : {formatPoints(explanation.autres_facteurs)}. Lecture : en rouge, ce qui augmente
        le risque de défaut de ce client ; en vert, ce qui le réduit (en points de pourcentage).
      </p>
    </Card>
  );
}
