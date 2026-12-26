import { EDUCATION_OPTIONS, MARRIAGE_OPTIONS } from "../../data/fields";
import { NumberField, SelectField } from "./inputs";

export default function StepProfile({ client, onChange, fieldErrors }) {
  return (
    <div className="grid gap-4 sm:grid-cols-2">
      <NumberField
        name="LIMIT_BAL" label="Plafond de crédit" unit="NT$" min={1} step={1000}
        value={client.LIMIT_BAL} onChange={onChange} error={fieldErrors.LIMIT_BAL}
      />
      <NumberField
        name="AGE" label="Âge" unit="ans" min={18} max={100}
        value={client.AGE} onChange={onChange} error={fieldErrors.AGE}
      />
      <SelectField
        name="EDUCATION" label="Niveau d'études" options={EDUCATION_OPTIONS}
        value={client.EDUCATION} onChange={onChange} error={fieldErrors.EDUCATION}
      />
      <SelectField
        name="MARRIAGE" label="Situation familiale" options={MARRIAGE_OPTIONS}
        value={client.MARRIAGE} onChange={onChange} error={fieldErrors.MARRIAGE}
      />
      <p className="text-xs text-slate-500 sm:col-span-2">
        Le sexe du client n'est pas demandé : cette variable a été retirée du modèle pour éviter toute
        discrimination.
      </p>
    </div>
  );
}