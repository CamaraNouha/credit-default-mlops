import { useEffect, useState } from "react";
import { api } from "./api/client";

export default function App() {
  const [health, setHealth] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    api.health().then(setHealth).catch((err) => setError(err.message));
  }, []);

  return (
    <main className="mx-auto max-w-xl p-10">
      <h1 className="text-2xl font-bold text-slate-900">Credit Risk — vérification</h1>
      {error && <p className="mt-4 rounded bg-red-100 p-3 text-red-700">{error}</p>}
      {health && (
        <pre className="mt-4 rounded bg-white p-4 text-sm shadow">
          {JSON.stringify(health, null, 2)}
        </pre>
      )}
    </main>
  );
}