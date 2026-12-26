import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

// Routes servies par FastAPI : en développement, Vite les redirige vers l'API.
const API_ROUTES = ["/health", "/predict", "/model-card", "/portfolio", "/explain", "/agent"];

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    port: 5173,
    proxy: Object.fromEntries(
      API_ROUTES.map((route) => [route, "http://127.0.0.1:8000"])
    ),
  },
  build: {
    // Le build est écrit directement là où FastAPI le sert.
    outDir: "../app/static",
    emptyOutDir: true,
  },
});