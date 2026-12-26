import { useEffect, useState } from "react";
import { NavLink } from "react-router-dom";
import { api } from "../../api/client";

// Icônes simples (SVG) pour le menu.
const ICONS = {
  dashboard: "M3 3h8v8H3V3zm10 0h8v5h-8V3zM3 13h8v8H3v-8zm10-3h8v11h-8V10z",
  analysis: "M6 2h9l5 5v15H6V2zm8 1.5V8h4.5M9 12h8M9 16h8M9 20h5",
  model: "M12 2 3 7v10l9 5 9-5V7l-9-5zm0 2.3 6.8 3.8L12 11.9 5.2 8.1 12 4.3zM5 9.8l6 3.4v6.6l-6-3.4V9.8zm8 10v-6.6l6-3.4v6.6l-6 3.4z",
};

function Icon({ name }) {
  return (
    <svg viewBox="0 0 24 24" className="h-5 w-5 shrink-0" fill="none" stroke="currentColor" strokeWidth="1.6"
      strokeLinejoin="round" aria-hidden="true">
      <path d={ICONS[name]} />
    </svg>
  );
}

const NAV = [
  { to: "/", label: "Tableau de bord", icon: "dashboard", end: true, testId: "nav-dashboard" },
  { to: "/analyse", label: "Nouvelle analyse", icon: "analysis", testId: "nav-analysis" },
  { to: "/modele", label: "Modèle en service", icon: "model", testId: "nav-model" },
];

const linkClass = ({ isActive }) =>
  `flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition ${
    isActive ? "bg-white/10 text-white" : "text-slate-300 hover:bg-white/5 hover:text-white"
  }`;

export default function Sidebar() {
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
    <aside className="flex flex-col gap-6 bg-slate-900 px-4 py-5 text-white lg:fixed lg:inset-y-0 lg:w-64">
      <div className="flex items-center gap-3 px-2">
        <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-indigo-500 font-bold">RC</div>
        <div>
          <p className="font-semibold leading-tight">Risque Crédit</p>
          <p className="text-xs text-slate-400">Espace analyste</p>
        </div>
      </div>

      <nav className="flex flex-row flex-wrap gap-1 lg:flex-col">
        <p className="hidden px-3 pb-1 text-xs font-semibold uppercase tracking-wider text-slate-500 lg:block">
          Menu
        </p>
        {NAV.map((item) => (
          <NavLink key={item.to} to={item.to} end={item.end} className={linkClass} data-testid={item.testId}>
            <Icon name={item.icon} />
            {item.label}
          </NavLink>
        ))}
      </nav>

      <div
        data-testid="api-status"
        className="mt-auto flex items-center gap-2 rounded-lg bg-white/5 px-3 py-2 text-xs text-slate-300"
      >
        <span className={`h-2 w-2 shrink-0 rounded-full ${online ? "bg-emerald-400" : "bg-red-400"}`} />
        {online ? `API en ligne · modèle ${health.model_version}` : "API indisponible"}
      </div>
    </aside>
  );
}