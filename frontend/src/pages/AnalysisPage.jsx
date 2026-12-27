import { useMemo, useRef, useState } from "react";
import { api } from "../api/client";
import FormStepper, { STEPS } from "../components/form/FormStepper";
import StepBills from "../components/form/StepBills";
import StepPaymentHistory from "../components/form/StepPaymentHistory";
import StepProfile from "../components/form/StepProfile";
import ClientHistoryChart from "../components/result/ClientHistoryChart";
import ExplanationPanel from "../components/result/ExplanationPanel";
import History from "../components/result/History";
import ResultPanel from "../components/result/ResultPanel";
import { EMPTY_CLIENT, STEP_FIELDS, toPayload } from "../data/fields";
import { CLIENT_FIABLE, CLIENT_INVALIDE, CLIENT_RISQUE } from "../data/presets";
import { useAnalyses } from "../state/AnalysesContext";

const STEP_COMPONENTS = [StepProfile, StepPaymentHistory, StepBills];

const buttonBase = "rounded-lg border px-3 py-2 text-sm font-medium transition disabled:opacity-40";

export default function AnalysisPage() {
  const [client, setClient] = useState(EMPTY_CLIENT);
  const [step, setStep] = useState(0);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [explanation, setExplanation] = useState(null);
  const lastRequest = useRef(0); // ignore l'explication d'une analyse remplacée entre-temps
  const analyses = useAnalyses();

  // Erreurs renvoyées par l'API (422), indexées par nom de champ.
  const fieldErrors = useMemo(
    () => Object.fromEntries((error?.body?.details ?? []).map((d) => [d.champ, d.message])),
    [error]
  );

  const updateField = (name, value) => setClient((current) => ({ ...current, [name]: value }));

  function loadPreset(data) {
    setClient({ ...EMPTY_CLIENT, ...data });
    setError(null);
    setResult(null);
    setExplanation(null);
  }

  function reset() {
    loadPreset({});
    setStep(0);
  }

  async function analyse(source = client) {
    setLoading(true);
    setError(null);
    setExplanation(null);
    const requestId = ++lastRequest.current;
    try {
      const payload = toPayload(source);
      const prediction = await api.predict(payload);
      setResult(prediction);
      // L'explication arrive juste après le résultat, sans le retarder.
      api.explain(payload)
        .then((body) => requestId === lastRequest.current && setExplanation(body))
        .catch(() => requestId === lastRequest.current && setExplanation({ indisponible: true }));
      analyses.add({
        probabilite_defaut: prediction.probabilite_defaut,
        decision: prediction.decision,
        model_version: prediction.model_version,
        plafond: source.LIMIT_BAL === "" ? null : Number(source.LIMIT_BAL),
        age: source.AGE === "" ? null : Number(source.AGE),
      });
    } catch (err) {
      setResult(null);
      setError(err);
      // Ouvre la première étape qui contient un champ en erreur.
      const details = err.body?.details ?? [];
      const firstStep = STEP_FIELDS.findIndex((fields) => details.some((d) => fields.includes(d.champ)));
      if (firstStep >= 0) setStep(firstStep);
    } finally {
      setLoading(false);
    }
  }

  function sendInvalidExample() {
    const data = { ...EMPTY_CLIENT, ...CLIENT_INVALIDE };
    setClient(data);
    analyse(data);
  }

  const CurrentStep = STEP_COMPONENTS[step];
  const isLastStep = step === STEPS.length - 1;

  return (
    <div className="space-y-6">
      <section className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Analyse d'un client</h1>
          <p className="text-sm text-slate-500">
            Saisissez le profil et l'historique des 6 derniers mois pour estimer la probabilité de défaut.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button type="button" data-testid="preset-fiable" onClick={() => loadPreset(CLIENT_FIABLE)}
            className={`${buttonBase} border-emerald-200 bg-emerald-50 text-emerald-800 hover:bg-emerald-100`}>
            Exemple : client fiable
          </button>
          <button type="button" data-testid="preset-risque" onClick={() => loadPreset(CLIENT_RISQUE)}
            className={`${buttonBase} border-amber-200 bg-amber-50 text-amber-800 hover:bg-amber-100`}>
            Exemple : client à risque
          </button>
          <button type="button" data-testid="send-invalid" onClick={sendInvalidExample}
            className={`${buttonBase} border-red-200 bg-red-50 text-red-700 hover:bg-red-100`}>
            Tester une requête invalide
          </button>
          <button type="button" data-testid="reset" onClick={reset}
            className={`${buttonBase} border-slate-200 bg-white text-slate-600 hover:bg-slate-50`}>
            Réinitialiser
          </button>
        </div>
      </section>

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="space-y-6 lg:col-span-2">
          {/* noValidate : on laisse l'API valider, pour afficher ses erreurs 422 explicites */}
          <form
            noValidate
            onSubmit={(e) => {
              e.preventDefault();
              analyse();
            }}
            className="space-y-5 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm"
          >
            <FormStepper step={step} onStepChange={setStep} fieldErrors={fieldErrors} />

            <div className="min-h-64">
              <CurrentStep client={client} onChange={updateField} fieldErrors={fieldErrors} />
            </div>

            <div className="flex items-center justify-between border-t border-slate-100 pt-4">
              <button type="button" disabled={step === 0} onClick={() => setStep((s) => s - 1)}
                className={`${buttonBase} border-slate-200 bg-white text-slate-600 hover:bg-slate-50`}>
                ← Précédent
              </button>
              <div className="flex gap-2">
                {!isLastStep && (
                  <button type="button" data-testid="next-step" onClick={() => setStep((s) => s + 1)}
                    className={`${buttonBase} border-slate-200 bg-white text-slate-700 hover:bg-slate-50`}>
                    Suivant →
                  </button>
                )}
                <button type="submit" data-testid="submit" disabled={loading}
                  className={`${buttonBase} border-indigo-600 bg-indigo-600 text-white hover:bg-indigo-700`}>
                  {loading ? "Analyse en cours…" : "Analyser le risque"}
                </button>
              </div>
            </div>
          </form>

          {result && !error && <ExplanationPanel explanation={explanation} />}
        </div>

        <aside className="space-y-6">
          <ResultPanel loading={loading} result={result} error={error} />
          <ClientHistoryChart client={client} />
          <History items={analyses.items.slice(0, 5)} />
        </aside>
      </div>
    </div>
  );
}
