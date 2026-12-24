import { useEffect, useState } from "react";
import { NavLink } from "react-router-dom";
import { api } from "../../api/client";

const linkClass = ({ isActive }) =>
  `rounded-lg px-3 py-2 text-sm font-medium transition ${
    isActive ? "bg-slate-900 text-white" : "text-slate-600 hover:bg-slate-100"
  }`;

export default function Header() {
  const [health, setHealth] = useState(null);
  const [down, setDown] = useState(false);

  // Vérifie l'état de l'API au chargement puis toutes les 30 secondes.
  useEffect(() => {
    let active = true;
    const check = () =>
      api
        .health()
        .then((h) => active && (setHealth(h), setDown(false)))
        .catch(() => active && setDown(true));
    check();
    const id = setInterval(check, 30000);
    return () => {
      active = false;
      clearInterval(id);
    };
  }, []);

  const online = health?.status === "ok" && !down;

  return (
    <header className="border-b border-slate-200 bg-white">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 py-4 sm:px-6">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-indigo-600 font-bold text-white">
            RC
          </div>
          <div>
            <p className="font-semibold text-slate-900">Risque Crédit</p>
            <p className="text-xs text-slate-500">Aide à la décision pour analystes crédit</p>
          </div>
        </div>

        <nav className="flex items-center gap-1">
          <NavLink to="/" end className={linkClass}>
            Analyse
          </NavLink>
          <NavLink to="/modele" className={linkClass}>
            Modèle en service
          </NavLink>
        </nav>

        <div
          data-testid="api-status"
          className="flex items-center gap-2 rounded-full border border-slate-200 px-3 py-1 text-xs text-slate-600"
        >
          <span className={`h-2 w-2 rounded-full ${online ? "bg-emerald-500" : "bg-red-500"}`} />
          {online ? `API en ligne · modèle ${health.model_version}` : "API indisponible"}
        </div>
      </div>
    </header>
  );
}