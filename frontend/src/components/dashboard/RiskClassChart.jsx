import {
  Bar, CartesianGrid, ComposedChart, Legend, Line, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";
import { formatPercent } from "../../utils/format";
import Card from "../ui/Card";

export default function RiskClassChart({ classes }) {
  const data = classes.map((c) => ({
    classe: c.classe,
    intervalle: `PD de ${Math.round(c.pd_min * 100)} à ${Math.round(c.pd_max * 100)} %`,
    Clients: c.n,
    "PD moyenne prédite": c.pd_moyenne,
    "Défaut observé": c.taux_defaut_observe,
  }));

  return (
    <Card>
      <h2 className="font-semibold text-slate-900">Classes de risque : volume et calibration</h2>
      <p className="text-xs text-slate-500">
        Barres : nombre de clients par classe. Courbes : PD prédite moyenne et défaut réellement observé.
        Plus les deux courbes sont proches, mieux le score est calibré.
      </p>
      <p className="mt-1 text-xs text-slate-400">
        A : 0-15 % · B : 15-35 % · C : 35-50 % · D : 50-60 % · E : 60-75 % · F : 75-100 %
      </p>
      <div className="mt-4 h-72">
        <ResponsiveContainer width="100%" height="100%">
          <ComposedChart data={data} margin={{ top: 5, right: 10, left: 0, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" vertical={false} />
            <XAxis dataKey="classe" tick={{ fontSize: 12 }} interval={0} />
            <YAxis yAxisId="n" tick={{ fontSize: 11 }} width={50} />
            <YAxis yAxisId="taux" orientation="right" domain={[0, 1]} tickFormatter={(v) => formatPercent(v, 0)}
              tick={{ fontSize: 11 }} width={50} />
            <Tooltip
              formatter={(value, name) => (name === "Clients" ? value : formatPercent(value))}
              labelFormatter={(label, items) => `Classe ${label} · ${items?.[0]?.payload?.intervalle ?? ""}`}
            />
            <Legend />
            <Bar yAxisId="n" dataKey="Clients" fill="#c7d2fe" radius={[4, 4, 0, 0]} />
            <Line yAxisId="taux" dataKey="PD moyenne prédite" stroke="#6366f1" strokeWidth={2} connectNulls />
            <Line yAxisId="taux" dataKey="Défaut observé" stroke="#ef4444" strokeWidth={2} connectNulls />
          </ComposedChart>
        </ResponsiveContainer>
      </div>
    </Card>
  );
}