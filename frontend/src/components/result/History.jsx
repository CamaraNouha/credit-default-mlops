import Card from "../ui/Card";
import { formatPercent } from "../../utils/format";
import { decisionLabel } from "./DecisionBadge";

export default function History({ items }) {
  if (items.length === 0) return null;
  return (
    <Card>
      <h2 className="mb-3 font-semibold text-slate-900">Dernières analyses</h2>
      <table className="w-full text-sm" data-testid="history">
        <thead>
          <tr className="text-left text-xs uppercase tracking-wide text-slate-500">
            <th className="py-1">Heure</th>
            <th className="py-1">PD</th>
            <th className="py-1">Décision</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-100">
          {items.map((item) => (
            <tr key={item.id}>
              <td className="py-1.5 text-slate-500">{new Date(item.at).toLocaleTimeString("fr-FR")}</td>
              <td className="py-1.5 font-medium">{formatPercent(item.probabilite_defaut)}</td>
              <td className="py-1.5">{decisionLabel(item.decision)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </Card>
  );
}