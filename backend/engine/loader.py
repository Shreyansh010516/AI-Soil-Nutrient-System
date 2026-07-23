"""
Engine loader.

Loads the trained models and encoders exactly once at application
startup and hands back a ready SoilNutrientEngine.
"""

from __future__ import annotations

import logging
import warnings
from pathlib import Path
from typing import Optional

import joblib

from .. import config
from .reference_data import load_reference_data
from .soil_nutrient_engine import SoilNutrientEngine

warnings.filterwarnings("ignore")
logger = logging.getLogger(__name__)

_engine: Optional[SoilNutrientEngine] = None


def _require(path: Path, description: str):
    if not Path(path).exists():
        raise FileNotFoundError(
            f"{description} not found at {path}. "
            f"Place the trained artefacts in {config.MODEL_DIR}."
        )
    return joblib.load(path)


def load_engine(force: bool = False) -> SoilNutrientEngine:
    """Builds (or returns the cached) engine instance."""
    global _engine

    if _engine is not None and not force:
        return _engine

    logger.info("Loading trained models and encoders...")

    rf_model = _require(config.RF_MODEL_PATH, "Random Forest model")
    catboost_model = _require(config.CATBOOST_MODEL_PATH, "CatBoost model")
    crop_encoder = _require(config.CROP_ENCODER_PATH, "Crop label encoder")
    soil_encoder = _require(config.SOIL_ENCODER_PATH, "Soil label encoder")
    fertilizer_encoder = _require(config.FERTILIZER_ENCODER_PATH, "Fertilizer label encoder")

    connection_factory = None
    try:
        from ..database import get_raw_connection

        connection_factory = get_raw_connection
    except Exception as exc:  # pragma: no cover - only when driver missing
        logger.warning("MySQL connector unavailable for reference load: %s", exc)

    reference = load_reference_data(
        source=config.REFERENCE_SOURCE,
        data_dir=config.DATA_DIR,
        connection_factory=connection_factory,
    )

    _engine = SoilNutrientEngine(
        rf_model=rf_model,
        catboost_model=catboost_model,
        crop_encoder=crop_encoder,
        soil_encoder=soil_encoder,
        fertilizer_encoder=fertilizer_encoder,
        reference=reference,
    )

    logger.info(
        "Engine ready | crops=%d soils=%d reference=%s",
        len(_engine.supported_crops()),
        len(_engine.supported_soil_types()),
        reference.source,
    )
    return _engine


def get_engine() -> SoilNutrientEngine:
    """FastAPI dependency."""
    if _engine is None:
        return load_engine()
    return _engine
