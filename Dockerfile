# ---------- Étape 1 : compilation de l'interface React ----------
FROM node:22-alpine AS frontend
WORKDIR /build/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
# vite.config.js écrit le build dans ../app/static, soit /build/app/static
RUN npm run build

# ---------- Étape 2 : image d'exécution ----------
FROM python:3.11-slim AS runtime

LABEL org.opencontainers.image.source="https://github.com/CamaraNouha/credit-default-mlops" \
      org.opencontainers.image.description="API de scoring du risque de défaut de crédit" \
      org.opencontainers.image.licenses="MIT"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    MODEL_DIR=/app/models

WORKDIR /app

# Utilisateur sans privilèges : le conteneur ne tourne pas en root.
RUN useradd --create-home --uid 10001 appuser

# Dépendances d'abord : cette couche reste en cache tant que requirements.txt ne change pas.
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY src/ ./src/
COPY app/ ./app/
COPY --from=frontend /build/app/static ./app/static
# Le build échoue explicitement si le modèle n'a pas été entraîné avant.
COPY models/model.joblib models/metadata.json ./models/

USER appuser
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request, sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2).status == 200 else 1)"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]