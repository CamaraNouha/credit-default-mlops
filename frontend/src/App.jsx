import { Route, Routes } from "react-router-dom";
import Sidebar from "./components/layout/Sidebar";
import AnalysisPage from "./pages/AnalysisPage";
import DashboardPage from "./pages/DashboardPage";
import ModelCardPage from "./pages/ModelCardPage";
import { AnalysesProvider } from "./state/AnalysesContext";

export default function App() {
  return (
    <AnalysesProvider>
      <div className="min-h-screen lg:flex">
        <Sidebar />
        <div className="flex min-h-screen flex-1 flex-col lg:pl-64">
          <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-8 sm:px-6">
            <Routes>
              <Route path="/" element={<DashboardPage />} />
              <Route path="/analyse" element={<AnalysisPage />} />
              <Route path="/modele" element={<ModelCardPage />} />
            </Routes>
          </main>
          <footer className="border-t border-slate-200 bg-white py-4 text-center text-xs text-slate-500">
            Données : UCI « Default of Credit Card Clients » · Mini-projet DevOps &amp; MLOps
          </footer>
        </div>
      </div>
    </AnalysesProvider>
  );
}