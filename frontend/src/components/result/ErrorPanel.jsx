// Affiche une erreur de l'API : code HTTP, message, champs en erreur, aide.

function showValue(value) {
  return value !== null && value !== undefined && typeof value !== "object";
}

export default function ErrorPanel({ error }) {
  const details = error?.body?.details ?? [];
  const help = error?.body?.aide;

  return (
    <div data-testid="error-panel" className="rounded-2xl border border-red-200 bg-red-50 p-5">
      <div className="flex flex-wrap items-center gap-2">
        <span data-testid="error-status" className="rounded bg-red-600 px-2 py-0.5 text-xs font-bold text-white">
          {error?.status ? `HTTP ${error.status}` : "Réseau"}
        </span>
        <h2 className="font-semibold text-red-800">{error?.message}</h2>
      </div>

      {details.length > 0 && (
        <ul className="mt-3 space-y-2">
          {details.map((detail, i) => (
            <li key={`${detail.champ}-${i}`} className="rounded-lg bg-white p-3 text-sm">
              <span className="font-mono font-semibold text-red-700">{detail.champ}</span>
              {" — "}
              {detail.message}
              {showValue(detail.valeur_recue) && (
                <span className="text-slate-500"> (reçu : {String(detail.valeur_recue)})</span>
              )}
            </li>
          ))}
        </ul>
      )}

      {help && <p className="mt-3 text-sm text-red-700">{help}</p>}
    </div>
  );
}