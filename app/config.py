"""Paramètres de l'application, lus depuis les variables d'environnement."""

import os
from pathlib import Path


class Settings:
    def __init__(self) -> None:
        self.model_dir = Path(os.getenv("MODEL_DIR", "models"))
        self.app_name = os.getenv("APP_NAME", "Credit Default Risk API")
        self.log_level = os.getenv("LOG_LEVEL", "INFO")


settings = Settings()