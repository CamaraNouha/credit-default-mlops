// Historique des analyses de l'analyste, partagé entre les pages et conservé dans le navigateur.
import { createContext, useContext, useEffect, useMemo, useState } from "react";

const STORAGE_KEY = "risque-credit:analyses";
const MAX_ITEMS = 200;

const AnalysesContext = createContext(null);

function load() {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    const items = raw ? JSON.parse(raw) : [];
    return Array.isArray(items) ? items : [];
  } catch {
    return [];
  }
}

export function AnalysesProvider({ children }) {
  const [items, setItems] = useState(load);

  useEffect(() => {
    try {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(items));
    } catch {
      // stockage indisponible (navigation privée...) : l'historique reste en mémoire
    }
  }, [items]);

  const value = useMemo(
    () => ({
      items,
      add: (analysis) =>
        setItems((current) =>
          [{ id: `${Date.now()}-${current.length}`, at: new Date().toISOString(), ...analysis }, ...current].slice(
            0,
            MAX_ITEMS
          )
        ),
      clear: () => setItems([]),
    }),
    [items]
  );

  return <AnalysesContext.Provider value={value}>{children}</AnalysesContext.Provider>;
}

export function useAnalyses() {
  const context = useContext(AnalysesContext);
  if (!context) throw new Error("useAnalyses doit être utilisé dans <AnalysesProvider>");
  return context;
}