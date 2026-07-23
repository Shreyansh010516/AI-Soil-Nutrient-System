"""
Application configuration.

All values come from environment variables (see .env.example).
No Colab paths, no hard-coded secrets.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent

load_dotenv(PROJECT_ROOT / ".env")


def _bool(name: str, default: bool = False) -> bool:
    return str(os.getenv(name, str(default))).strip().lower() in {"1", "true", "yes", "on"}


def _int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, default))
    except (TypeError, ValueError):
        return default


# ----------------------------------------------------------
# Paths (portable, project relative)
# ----------------------------------------------------------

MODEL_DIR = Path(os.getenv("MODEL_DIR", BASE_DIR / "models"))
DATA_DIR = Path(os.getenv("DATA_DIR", BASE_DIR / "data"))
FRONTEND_DIR = Path(os.getenv("FRONTEND_DIR", PROJECT_ROOT / "frontend"))

RF_MODEL_PATH = MODEL_DIR / "rf_tuned_v1.joblib"
CATBOOST_MODEL_PATH = MODEL_DIR / "catboost_tuned_v1.joblib"
CROP_ENCODER_PATH = MODEL_DIR / "crop_type_label_encoder.joblib"
SOIL_ENCODER_PATH = MODEL_DIR / "soil_type_label_encoder.joblib"
FERTILIZER_ENCODER_PATH = MODEL_DIR / "fertilizer_label_encoder.joblib"

# ----------------------------------------------------------
# Database
# ----------------------------------------------------------

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = _int("DB_PORT", 3306)
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_NAME = os.getenv("DB_NAME", "soil_nutrient_system")
DB_POOL_SIZE = _int("DB_POOL_SIZE", 5)

# ----------------------------------------------------------
# Reference data source
# ----------------------------------------------------------
# "mysql" -> load the agronomic reference tables from MySQL (preferred)
# "csv"   -> load them from backend/data/*.csv (fallback / offline)
# "auto"  -> try MySQL first, fall back to CSV
REFERENCE_SOURCE = os.getenv("REFERENCE_SOURCE", "auto").strip().lower()

# ----------------------------------------------------------
# Security / JWT
# ----------------------------------------------------------

JWT_SECRET = os.getenv("JWT_SECRET", "")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
JWT_EXPIRE_MINUTES = _int("JWT_EXPIRE_MINUTES", 720)

# ----------------------------------------------------------
# Server
# ----------------------------------------------------------

APP_NAME = "AI Based Soil Nutrient Analysis and Fertilizer Recommendation System"
APP_VERSION = "1.0.0"
DEBUG = _bool("DEBUG", False)
SERVE_FRONTEND = _bool("SERVE_FRONTEND", True)

_origins = os.getenv("CORS_ORIGINS", "*").strip()
CORS_ORIGINS = ["*"] if _origins == "*" else [o.strip() for o in _origins.split(",") if o.strip()]
