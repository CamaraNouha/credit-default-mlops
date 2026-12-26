import { STEP_FIELDS } from "../../data/fields";

export const STEPS = ["Profil", "Historique de paiement", "Factures et remboursements"];

export default function FormStepper({ step, onStepChange, fieldErrors }) {
  return (
    <ol className="grid grid-cols-1 gap-2 sm:grid-cols-3">
      {STEPS.map((label, i) => {
        const active = i === step;
        const errors = STEP_FIELDS[i].filter((field) => fieldErrors[field]).length;
        return (
          <li key={label}>
            <button
              type="button"
              data-testid={`step-${i + 1}`}
              onClick={() => onStepChange(i)}
              className={`w-full rounded-xl border px-3 py-2 text-left transition ${
                active
                  ? "border-indigo-600 bg-indigo-50"
                  : "border-slate-200 bg-white hover:border-slate-300"
              }`}
            >
              <span className={`block text-xs font-semibold ${active ? "text-indigo-600" : "text-slate-400"}`}>
                Étape {i + 1}
              </span>
              <span className="flex items-center justify-between gap-2 text-sm font-medium text-slate-800">
                {label}
                {errors > 0 && (
                  <span className="rounded-full bg-red-100 px-2 text-xs font-semibold text-red-700">
                    {errors}
                  </span>
                )}
              </span>
            </button>
          </li>
        );
      })}
    </ol>
  );
}