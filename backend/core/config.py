import os
from pathlib import Path
from pydantic import BaseModel
from pydantic_settings import BaseSettings
from typing import Optional, List, Dict, Any

# Root directories
BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = BASE_DIR / "data"
CASES_DIR = DATA_DIR / "cases"
MODELS_DIR = BASE_DIR / "models"
CHECKPOINTS_DIR = MODELS_DIR / "checkpoints"

# Ensure essential directories exist
for directory in [DATA_DIR, CASES_DIR, MODELS_DIR, CHECKPOINTS_DIR]:
    directory.mkdir(parents=True, exist_ok=True)

class Settings(BaseSettings):
    PROJECT_NAME: str = "PS 26143 — Oil Spill Detection & Attribution System"
    VERSION: str = "1.0.0"
    API_PREFIX: str = "/api/v1"
    DEBUG: bool = True

    # Path settings
    BASE_DIR: Path = BASE_DIR
    DATA_DIR: Path = DATA_DIR
    CASES_ROOT: Path = CASES_DIR
    MODELS_DIR: Path = MODELS_DIR
    CHECKPOINTS_DIR: Path = CHECKPOINTS_DIR
    DEFAULT_CASE_ID: str = "CASE-001_MUMBAI_OFFSHORE"

    # Processing defaults
    DEFAULT_LEE_WINDOW: int = 5
    DEFAULT_WINDAGE_FACTOR: float = 0.03  # Standard 3% wind leeway
    DEFAULT_DIFFUSION_COEFF: float = 10.0  # m^2/s

    # Attribution weights
    WEIGHT_PROXIMITY: float = 0.35
    WEIGHT_ALIGNMENT: float = 0.20
    WEIGHT_SPEED_ANOMALY: float = 0.20
    WEIGHT_AIS_GAP: float = 0.15
    WEIGHT_VESSEL_TYPE: float = 0.10

    # Third-party API keys (override via environment variable TOMTOM_API_KEY)
    TOMTOM_API_KEY: str = os.environ.get("TOMTOM_API_KEY", "")

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"

settings = Settings()
