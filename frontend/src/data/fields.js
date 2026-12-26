// Description des champs du formulaire (miroir des règles de l'API).
// La validation définitive reste faite par l'API : ces données servent à l'affichage.

export const MONTH_INDEXES = [1, 2, 3, 4, 5, 6]; // 1 = mois le plus récent

export const MONTHS = MONTH_INDEXES.map((index) => ({
  index,
  short: `M-${index}`,
  label: index === 1 ? "Dernier mois" : `Il y a ${index} mois`,
}));

// Du plus ancien au plus récent, pour une lecture chronologique de gauche à droite.
export const TIMELINE = [...MONTHS].reverse();

export const EDUCATION_OPTIONS = [
  { value: 1, label: "Master / doctorat" },
  { value: 2, label: "Université" },
  { value: 3, label: "Lycée" },
  { value: 4, label: "Autre" },
];

export const MARRIAGE_OPTIONS = [
  { value: 1, label: "Marié(e)" },
  { value: 2, label: "Célibataire" },
  { value: 3, label: "Autre" },
];

export const PAY_STATUS_OPTIONS = [
  { value: -2, label: "Aucune utilisation" },
  { value: -1, label: "Payé intégralement" },
  { value: 0, label: "Paiement minimum" },
  ...[1, 2, 3, 4, 5, 6, 7, 8].map((n) => ({
    value: n,
    label: `${n} mois de retard`,
  })),
];

export const PAY_FIELDS = MONTH_INDEXES.map((i) => `PAY_${i}`);
export const BILL_FIELDS = MONTH_INDEXES.map((i) => `BILL_AMT${i}`);
export const PAY_AMT_FIELDS = MONTH_INDEXES.map((i) => `PAY_AMT${i}`);

// Champs de chaque étape du formulaire (pour signaler les erreurs par étape).
export const STEP_FIELDS = [
  ["LIMIT_BAL", "AGE", "EDUCATION", "MARRIAGE"],
  PAY_FIELDS,
  [...BILL_FIELDS, ...PAY_AMT_FIELDS],
];

export const ALL_FIELDS = STEP_FIELDS.flat();

export const EMPTY_CLIENT = Object.fromEntries(ALL_FIELDS.map((f) => [f, ""]));

// Formulaire -> corps JSON de la requête.
// Un champ vide n'est pas envoyé : l'API répondra par une 422 explicite.
export function toPayload(client) {
  const payload = {};
  for (const [field, value] of Object.entries(client)) {
    if (value === "" || value === null || value === undefined) continue;
    const number = Number(value);
    payload[field] = Number.isNaN(number) ? value : number;
  }
  return payload;
}

// Couleur associée à un statut de paiement.
export function statusTone(value) {
  if (value === "" || value === null || value === undefined) return "neutral";
  const v = Number(value);
  if (v === -1) return "good";
  if (v === 0) return "info";
  if (v === 1) return "warn";
  if (v >= 2) return "bad";
  return "neutral";
}