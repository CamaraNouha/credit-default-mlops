// Champs de saisie réutilisables, avec affichage de l'erreur renvoyée par l'API.

export function inputClass(error) {
  const base =
    "w-full rounded-lg border bg-white px-3 py-2 text-sm text-slate-800 outline-none transition focus:ring-2";
  return error
    ? `${base} border-red-400 focus:border-red-500 focus:ring-red-100`
    : `${base} border-slate-300 focus:border-indigo-500 focus:ring-indigo-100`;
}

export function FieldError({ message }) {
  if (!message) return null;
  return <p className="mt-1 text-xs text-red-600">{message}</p>;
}

export function NumberField({ name, label, unit, value, onChange, error, ...rest }) {
  return (
    <label className="block">
      <span className="mb-1 block text-sm font-medium text-slate-700">
        {label}
        {unit && <span className="font-normal text-slate-400"> ({unit})</span>}
      </span>
      <input
        type="number"
        name={name}
        data-testid={`field-${name}`}
        value={value}
        onChange={(e) => onChange(name, e.target.value)}
        className={inputClass(error)}
        {...rest}
      />
      <FieldError message={error} />
    </label>
  );
}

export function SelectField({ name, label, value, options, onChange, error }) {
  return (
    <label className="block">
      {label && <span className="mb-1 block text-sm font-medium text-slate-700">{label}</span>}
      <select
        name={name}
        data-testid={`field-${name}`}
        value={value}
        onChange={(e) => onChange(name, e.target.value)}
        className={inputClass(error)}
      >
        <option value="">Choisir…</option>
        {options.map((option) => (
          <option key={option.value} value={option.value}>
            {option.label}
          </option>
        ))}
      </select>
      <FieldError message={error} />
    </label>
  );
}