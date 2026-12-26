// Formats d'affichage en français.

export function formatPercent(value, digits = 1) {
  if (value === null || value === undefined) return "—";
  return `${(value * 100).toLocaleString("fr-FR", { maximumFractionDigits: digits })} %`;
}

export function formatAmount(value) {
  if (value === "" || value === null || value === undefined) return "—";
  return Number(value).toLocaleString("fr-FR");
}

export function formatMillions(value) {
  if (value === null || value === undefined) return "—";
  return `${(value / 1e6).toLocaleString("fr-FR", { maximumFractionDigits: 1 })} M`;
}

export function formatNumber(value, digits = 3) {
  if (value === null || value === undefined) return "—";
  return Number(value).toLocaleString("fr-FR", { maximumFractionDigits: digits });
}

export function formatDateTime(value) {
  if (!value) return "—";
  return new Date(value).toLocaleString("fr-FR");
}