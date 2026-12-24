import { useEffect, useState } from "react";
import { api } from "../api/client";
import ErrorPanel from "../components/result/ErrorPanel";
import Card from "../components/ui/Card";
import { formatDateTime, formatNumber, formatPercent } from "../utils/format";

const METRIC_LABELS = {
  f1_macro: "F1 macro",
  roc_auc: "AUC ROC",
  gini: "Gini",
  precision_defaut: "Précision (défaut)",
  recall_defaut: "Rappel (défaut)",
  accuracy: "Exactitude",
};

function Info({ label, value, mono = false }) {
  return (
    <div className="rounded-xl bg-slate-50 p-3">
      <dt className="text-xs uppercase tracking-wide text-slate-500">{label}</dt>
      <dd className={`mt-1 break-all font-medium text-slate-900 ${mono ? "font-mono text-sm" : ""}`}>
        {value ?? "—"}
      </dd>
    </div>
  );
}

export default function ModelCardPage() {
  const [card, setCard] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    api.modelCard().then(setCard).catch(setError);
  }, []);

  if (error) return <ErrorPanel error={error} />;
  if (!card) return <p className="text-slate-500">Chargement de la fiche du modèle…</p>;

  const metrics = card.metrics ?? {};
  const params = card.params ?? {};
  const data = card.data ?? {};

  return (
    <div className="space-y-6" data-testid="model-card">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Modèle en service</h1>
        <p className="text-sm text-slate-500">
          Fiche générée à partir des métadonnées du modèle actuellement chargé par l'API.
        </p>
      </div>

      <Card>
        <dl className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <Info label="Version" value={card.model_version} />
          <Info label="Architecture" value={card.architecture} />
          <Info label="Configuration" value={card.config} />
          <Info label="Données" value={card.dataset_version} />
          <Info label="Commit Git" value={card.git_commit} mono />
          <Info label="Entraîné le" value={formatDateTime(card.trained_at)} />
          <Info label="Run MLflow" value={card.mlflow_run_id} mono />
          <Info label="Empreinte des données" value={card.dataset_sha256?.slice(0, 16)} mono />
        </dl>
      </Card>

      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <h2 className="mb-3 font-semibold text-slate-900">Performances</h2>
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-xs uppercase tracking-wide text-slate-500">
                <th className="py-2">Métrique</th>
                <th className="py-2 text-right">Validation</th>
                <th className="py-2 text-right">Test</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {Object.entries(METRIC_LABELS).map(([key, label]) => (
                <tr key={key}>
                  <td className="py-2">{label}</td>
                  <td className="py-2 text-right font-medium">{formatNumber(metrics.validation?.[key])}</td>
                  <td className="py-2 text-right font-medium">{formatNumber(metrics.test?.[key])}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>

        <Card className="space-y-4">
          <div>
            <h2 className="mb-2 font-semibold text-slate-900">Hyperparamètres</h2>
            <ul className="space-y-1 text-sm">
              {Object.entries(params).map(([key, value]) => (
                <li key={key} className="flex justify-between gap-2">
                  <span className="font-mono text-slate-500">{key}</span>
                  <span className="font-medium">{String(value)}</span>
                </li>
              ))}
            </ul>
          </div>
          <div>
            <h2 className="mb-2 font-semibold text-slate-900">Jeu de données</h2>
            <ul className="space-y-1 text-sm">
              <li className="flex justify-between"><span className="text-slate-500">Entraînement</span><span>{data.n_train ?? "—"}</span></li>
              <li className="flex justify-between"><span className="text-slate-500">Validation</span><span>{data.n_val ?? "—"}</span></li>
              <li className="flex justify-between"><span className="text-slate-500">Test</span><span>{data.n_test ?? "—"}</span></li>
              <li className="flex justify-between"><span className="text-slate-500">Taux de défaut</span><span>{formatPercent(data.taux_defaut)}</span></li>
            </ul>
          </div>
        </Card>
      </div>
    </div>
  );
}