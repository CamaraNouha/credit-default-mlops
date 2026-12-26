import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { formatPercent } from "../../utils/format";
import Card from "../ui/Card";

export default function AgeBandChart({ bands }) {
  const data = bands.map((b) => ({
    tranche: b.tranche,
    "Taux de refus": b.taux_refus,
    "Défaut observé": b.taux_defaut_observe,
    n: b.n,
  }));

  return (
    <Card>
      <h2 className="font-semibold text-slate-900">Suivi par tranche d'âge</h2>
      <p className="text-xs text-slate-500">
        Contrôle d'équité : le taux de refus doit suivre le risque réellement observé dans chaque tranche.
      </p>
      <div className="mt-4 h-64">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={data} margin={{ top: 5, right: 10, left: 0, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" vertical={false} />
            <XAxis dataKey="tranche" tick={{ fontSize: 11 }} />
            <YAxis tickFormatter={(v) => formatPercent(v, 0)} tick={{ fontSize: 11 }} width={50} />
            <Tooltip formatter={(value) => formatPercent(value)} labelFormatter={(label) => `${label} ans`} />
            <Legend />
            <Bar dataKey="Taux de refus" fill="#f59e0b" radius={[4, 4, 0, 0]} />
            <Bar dataKey="Défaut observé" fill="#ef4444" radius={[4, 4, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </Card>
  );
}