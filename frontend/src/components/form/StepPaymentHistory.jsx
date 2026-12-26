import { PAY_FIELDS, PAY_STATUS_OPTIONS, TIMELINE, statusTone } from "../../data/fields";
import { SelectField } from "./inputs";

const TONES = {
  neutral: "border-slate-200 bg-slate-50",
  good: "border-emerald-200 bg-emerald-50",
  info: "border-sky-200 bg-sky-50",
  warn: "border-amber-200 bg-amber-50",
  bad: "border-red-200 bg-red-50",
};

export default function StepPaymentHistory({ client, onChange, fieldErrors }) {
  const statuses = PAY_FIELDS.map((f) => client[f]).filter((v) => v !== "").map(Number);
  const lateMonths = statuses.filter((v) => v >= 1).length;
  const worstDelay = Math.max(0, ...statuses);

  return (
    <div className="space-y-4">
      <p className="text-sm text-slate-600">
        Statut de remboursement de chacun des 6 derniers mois, du plus ancien au plus récent.
      </p>

      <div className="grid grid-cols-2 gap-3 md:grid-cols-3">
        {TIMELINE.map((month) => {
          const field = `PAY_${month.index}`;
          return (
            <div key={field} className={`rounded-xl border p-3 ${TONES[statusTone(client[field])]}`}>
              <p className="mb-2 text-xs font-semibold text-slate-600">
                {month.label} <span className="font-normal text-slate-400">({month.short})</span>
              </p>
              <SelectField
                name={field} options={PAY_STATUS_OPTIONS}
                value={client[field]} onChange={onChange} error={fieldErrors[field]}
              />
            </div>
          );
        })}
      </div>

      <div className="flex flex-wrap gap-3 text-sm">
        <span className="rounded-lg bg-slate-100 px-3 py-1">
          Mois en retard : <strong>{lateMonths} / 6</strong>
        </span>
        <span className="rounded-lg bg-slate-100 px-3 py-1">
          Pire retard : <strong>{worstDelay} mois</strong>
        </span>
      </div>
    </div>
  );
}