// Client unique pour toutes les requêtes vers l'API FastAPI.

export class ApiError extends Error {
  constructor(message, status, body) {
    super(message);
    this.status = status;
    this.body = body; // contient "details" (champs en erreur) et "aide" pour les 422
  }
}

async function request(path, options = {}) {
  let response;
  try {
    response = await fetch(path, {
      headers: { "Content-Type": "application/json" },
      ...options,
    });
  } catch {
    throw new ApiError("Impossible de joindre l'API. Vérifiez que le serveur est démarré.", 0, null);
  }

  let body = null;
  try {
    body = await response.json();
  } catch {
    body = null;
  }

  if (!response.ok) {
    const message = body?.erreur || body?.detail || `Erreur HTTP ${response.status}`;
    throw new ApiError(message, response.status, body);
  }
  return body;
}

export const api = {
  health: () => request("/health"),
  modelCard: () => request("/model-card"),
  portfolio: () => request("/portfolio"),
  predict: (client) =>
    request("/predict", { method: "POST", body: JSON.stringify(client) }),
  explain: (client) =>
    request("/explain", { method: "POST", body: JSON.stringify(client) }),
};
