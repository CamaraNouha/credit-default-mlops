import { Link } from "react-router-dom";
import { DECISION_META } from "../../data/decisions";
import { useAnalyses } from "../../state/AnalysesContext";
import { formatAmount, formatDateTime, formatPercent } from "../../utils/format";
import Card from "../ui/Card";

function exportCsv(items) {
  const header = ["date", "plafond", "age", "probabilite_defaut", "decision", "model_version"];
  const rows = items.map((i) =>
    [i.at, i.plafond ?? "", i.age ?? "", i.probabilite_defaut, i.decision, i.model_version].join(";")
  );
  const blob = new Blob([[header.join(";"), ...rows].join("\n")], { type: "text/csv;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = "analyses-credit.csv";
  link.click();
  URL.revokeObjectURL(url);
}

export default function AnalystActivity() {
  const { items, clear } = useAnalyses();
  const counts = Object.fromEntries(Object.keys(DECISION_META).map((d) => [d, 0]));
  items.forEach((i) => {
    counts[i.decision] = (counts[i.decision] ?? 0) + 1;
  });

  return (
    <Card data-testid="analyst-activity">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="font-semibold text-slate-900">Mes dossiers analysés</h2>
          <p className="text-xs text-slate-500">Analyses réalisées depuis ce navigateur.</p>
        </div>
        <div className="flex gap-2">
          <Link to="/analyse" className="rounded-lg bg-indigo-600 px-3 py-2 text-sm font-medium text-white hover:bg-indigo-700">
            Nouvelle analyse
          </Link>
          <button type="button" disabled={items.length === 0} onClick={() => exportCsv(items)}
            className="rounded-lg border border-slate-200 px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-40">
            Exporter (CSV)
          </button>
          <button type="button" disabled={items.length === 0} onClick={clear}
            className="rounded-lg border border-slate-200 px-3 py-2 text-sm font-medium text-slate-500 hover:bg-slate-50 disabled:opacity-40">
            Effacer
          </button>
        </div>
      </div>

      <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-4">
        <div className="rounded-xl bg-slate-50 p-3">
          <p className="text-xs text-slate-500">Dossiers</p>
          <p className="text-xl font-bold text-slate-900" data-testid="activity-count">{items.length}</p>
        </div>
        {Object.entries(DECISION_META).map(([key, meta]) => (
          <div key={key} className="rounded-xl bg-slate-50 p-3">
            <p className="text-xs text-slate-500">{meta.label}</p>
            <p className="text-xl font-bold" style={{ color: meta.color }}>{counts[key]}</p>
          </div>
        ))}
      </div>

      {items.length === 0 ? (
        <p className="mt-4 text-sm text-slate-500">Aucun dossier pour l'instant.</p>
      ) : (
        <div className="mt-4 overflow-x-auto">
          <table className="w-full whitespace-nowrap text-sm">
            <thead>
              <tr className="text-left text-xs uppercase tracking-wide text-slate-500">
                <th className="py-2">Date</th>
                <th className="py-2 text-right">Plafond (NT$)</th>
                <th className="py-2 text-right">Âge</th>
                <th className="py-2 text-right">PD</th>
                <th className="py-2 pl-6">Décision</th>
                <th className="py-2 pl-3">Modèle</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {items.slice(0, 10).map((item) => (
                <tr key={item.id}>
                  <td className="py-2 text-slate-500">{formatDateTime(item.at)}</td>
                  <td className="py-2 text-right">{formatAmount(item.plafond)}</td>
                  <td className="py-2 text-right">{item.age ?? "—"}</td>
                  <td className="py-2 text-right font-medium">{formatPercent(item.probabilite_defaut)}</td>
                  <td className="py-2 pl-6">
                    <span className="rounded-full px-2 py-0.5 text-xs font-semibold text-white"
                      style={{ background: DECISION_META[item.decision]?.color ?? "#64748b" }}>
                      {DECISION_META[item.decision]?.label ?? item.decision}
                    </span>
                  </td>
                  <td className="py-2 pl-3 font-mono text-xs text-slate-500">{item.model_version}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </Card>
  );
}