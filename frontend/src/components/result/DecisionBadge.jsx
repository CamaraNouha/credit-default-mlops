const DECISIONS = {
  ACCORD: {
    label: "Accord",
    classes: "border-emerald-200 bg-emerald-50 text-emerald-800",
    text: "Risque faible : le crédit peut être accordé automatiquement.",
  },
  ETUDE_MANUELLE: {
    label: "Étude manuelle",
    classes: "border-amber-200 bg-amber-50 text-amber-800",
    text: "Zone grise : un analyste doit examiner le dossier.",
  },
  REFUS: {
    label: "Refus",
    classes: "border-red-200 bg-red-50 text-red-800",
    text: "Risque élevé de défaut : le crédit est refusé.",
  },
};

export default function DecisionBadge({ decision }) {
  const info = DECISIONS[decision];
  if (!info) return null;
  return (
    <div data-testid="decision" data-decision={decision} className={`rounded-xl border p-4 ${info.classes}`}>
      <p className="text-lg font-bold">{info.label}</p>
      <p className="text-sm">{info.text}</p>
    </div>
  );
}

export function decisionLabel(decision) {
  return DECISIONS[decision]?.label ?? decision;
}