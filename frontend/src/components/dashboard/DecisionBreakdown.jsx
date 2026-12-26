import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";
import { DECISION_META } from "../../data/decisions";
import { formatMillions, formatPercent } from "../../utils/format";
import Card from "../ui/Card";

export default function DecisionBreakdown({ decisions }) {
  const data = decisions.map((d) => ({ ...d, name: DECISION_META[d.decision].label }));

  return (
    <Card>
      <h2 className="font-semibold text-slate-900">Décisions et risque réalisé</h2>
      <p className="text-xs text-slate-500">Part des dossiers, encours autorisé (NT$) et défaut réellement observé par décision.</p>

      <div className="mt-4 grid items-center gap-4 sm:grid-cols-[160px_1fr]">
        <div className="h-40">
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie data={data} dataKey="n" nameKey="name" innerRadius="55%" outerRadius="90%" paddingAngle={2}>
                {data.map((d) => (
                  <Cell key={d.decision} fill={DECISION_META[d.decision].color} />
                ))}
              </Pie>
              <Tooltip formatter={(value, name) => [`${value} dossiers`, name]} />
            </PieChart>
          </ResponsiveContainer>
        </div>

        <table className="w-full whitespace-nowrap text-sm">
          <thead>
            <tr className="text-left text-xs uppercase tracking-wide text-slate-500">
              <th className="py-2">Décision</th>
              <th className="py-2 pl-3 text-right">Part</th>
              <th className="py-2 pl-3 text-right">Encours</th>
              <th className="py-2 pl-3 text-right">Défaut</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {data.map((d) => (
              <tr key={d.decision}>
                <td className="py-2">
                  <span className="mr-2 inline-block h-2.5 w-2.5 rounded-full" style={{ background: DECISION_META[d.decision].color }} />
                  {d.name}
                </td>
                <td className="py-2 pl-3 text-right font-medium">{formatPercent(d.part)}</td>
                <td className="py-2 pl-3 text-right">{formatMillions(d.encours)}</td>
                <td className="py-2 pl-3 text-right font-semibold">{formatPercent(d.taux_defaut_observe)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Card>
  );
}