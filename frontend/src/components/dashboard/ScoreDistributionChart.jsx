import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import Card from "../ui/Card";

export default function ScoreDistributionChart({ histogram, approveBelow, refuseFrom }) {
  const data = histogram.map((b) => ({
    tranche: `${Math.round(b.debut * 100)}`,
    "Bons payeurs": b.n_sain,
    "Défauts": b.n_defaut,
  }));

  return (
    <Card>
      <h2 className="font-semibold text-slate-900">Distribution des scores</h2>
      <p className="text-xs text-slate-500">
        Nombre de clients par tranche de PD (en %). Seuils : accord sous {Math.round(approveBelow * 100)} %,
        refus à partir de {Math.round(refuseFrom * 100)} %.
      </p>
      <div className="mt-4 h-64">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={data} margin={{ top: 5, right: 10, left: 0, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" vertical={false} />
            <XAxis dataKey="tranche" tick={{ fontSize: 11 }} />
            <YAxis tick={{ fontSize: 11 }} width={45} />
            <Tooltip labelFormatter={(label) => `PD à partir de ${label} %`} />
            <Legend />
            <Bar dataKey="Bons payeurs" stackId="a" fill="#10b981" />
            <Bar dataKey="Défauts" stackId="a" fill="#ef4444" radius={[4, 4, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </Card>
  );
}