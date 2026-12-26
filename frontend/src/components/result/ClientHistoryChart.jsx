import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { TIMELINE, statusTone } from "../../data/fields";
import { formatAmount } from "../../utils/format";
import Card from "../ui/Card";

const DOT = {
  neutral: "bg-slate-300",
  good: "bg-emerald-500",
  info: "bg-sky-500",
  warn: "bg-amber-500",
  bad: "bg-red-500",
};

// Résumé visuel des 6 derniers mois du client, visible en permanence à côté du résultat.
export default function ClientHistoryChart({ client }) {
  const data = TIMELINE.map((m) => ({
    mois: m.short,
    Facture: Number(client[`BILL_AMT${m.index}`]) || 0,
    Remboursement: Number(client[`PAY_AMT${m.index}`]) || 0,
  }));

  return (
    <Card data-testid="client-history">
      <h2 className="font-semibold text-slate-900">Historique du client sur 6 mois</h2>
      <div className="mt-3 flex justify-between px-2">
        {TIMELINE.map((m) => {
          const value = client[`PAY_${m.index}`];
          return (
            <div key={m.index} className="flex flex-col items-center gap-1 text-xs text-slate-500"
              title={value === "" ? "Non renseigné" : `Statut ${value}`}>
              <span className={`h-3 w-3 rounded-full ${DOT[statusTone(value)]}`} />
              {m.short}
            </div>
          );
        })}
      </div>
      <div className="mt-3 h-40">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={data} margin={{ top: 5, right: 5, left: 0, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" vertical={false} />
            <XAxis dataKey="mois" tick={{ fontSize: 10 }} />
            <YAxis tick={{ fontSize: 10 }} tickFormatter={formatAmount} width={55} />
            <Tooltip formatter={(value) => `${formatAmount(value)} NT$`} />
            <Bar dataKey="Facture" fill="#6366f1" radius={[3, 3, 0, 0]} />
            <Bar dataKey="Remboursement" fill="#10b981" radius={[3, 3, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
      <p className="text-xs text-slate-500">
        Pastilles : vert = payé, bleu = minimum, orange = 1 mois de retard, rouge = 2 mois ou plus.
      </p>
    </Card>
  );
}