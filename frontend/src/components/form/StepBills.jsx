import {
  Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";
import { TIMELINE } from "../../data/fields";
import { formatAmount } from "../../utils/format";
import { FieldError, inputClass } from "./inputs";

export default function StepBills({ client, onChange, fieldErrors }) {
  const chartData = TIMELINE.map((month) => ({
    mois: month.short,
    Facture: Number(client[`BILL_AMT${month.index}`]) || 0,
    Remboursement: Number(client[`PAY_AMT${month.index}`]) || 0,
  }));

  return (
    <div className="space-y-5">
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="text-left text-xs uppercase tracking-wide text-slate-500">
              <th className="py-2 pr-3">Mois</th>
              <th className="py-2 pr-3">Facture (NT$)</th>
              <th className="py-2">Remboursement (NT$)</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {TIMELINE.map((month) => {
              const bill = `BILL_AMT${month.index}`;
              const paid = `PAY_AMT${month.index}`;
              return (
                <tr key={month.index}>
                  <td className="py-2 pr-3 font-medium text-slate-700">
                    {month.label} <span className="text-xs text-slate-400">({month.short})</span>
                  </td>
                  <td className="py-2 pr-3">
                    <input
                      type="number" step={100} data-testid={`field-${bill}`}
                      value={client[bill]} onChange={(e) => onChange(bill, e.target.value)}
                      className={inputClass(fieldErrors[bill])}
                    />
                    <FieldError message={fieldErrors[bill]} />
                  </td>
                  <td className="py-2">
                    <input
                      type="number" min={0} step={100} data-testid={`field-${paid}`}
                      value={client[paid]} onChange={(e) => onChange(paid, e.target.value)}
                      className={inputClass(fieldErrors[paid])}
                    />
                    <FieldError message={fieldErrors[paid]} />
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      <div className="h-56">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={chartData} margin={{ top: 5, right: 10, left: 10, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" vertical={false} />
            <XAxis dataKey="mois" tick={{ fontSize: 12 }} />
            <YAxis tick={{ fontSize: 12 }} tickFormatter={formatAmount} width={70} />
            <Tooltip formatter={(value) => `${formatAmount(value)} NT$`} />
            <Legend />
            <Bar dataKey="Facture" fill="#6366f1" radius={[4, 4, 0, 0]} />
            <Bar dataKey="Remboursement" fill="#10b981" radius={[4, 4, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
      <p className="text-xs text-slate-500">
        Une facture négative signifie que le client a trop payé : la banque lui doit de l'argent.
      </p>
    </div>
  );
}