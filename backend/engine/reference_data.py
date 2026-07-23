"""
Reference data provider.

Loads the six agronomic lookup tables from MySQL (preferred) or from
the bundled CSV files, and normalises the column names so the engine
sees one consistent schema either way.

Why normalisation is needed
---------------------------
The supplied CSV and the supplied MySQL dump disagree on two points:

  * fertilizer_composition
        CSV   : nitrogen, phosphorus, potassium
        MySQL : nitrogen_percent, phosphorus_percent, potassium_percent
  * organic_alternatives
        CSV   : contains an unnamed empty column between
                chemical_npk_grade and organic_alternative

Both are mapped onto the CSV-style names the original notebook used,
so no engine logic had to change.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

import pandas as pd

from .soil_nutrient_engine import ReferenceData

logger = logging.getLogger(__name__)

# ----------------------------------------------------------
# Canonical column names expected by the engine
# ----------------------------------------------------------

_COLUMN_ALIASES = {
    "nitrogen_percent": "nitrogen",
    "phosphorus_percent": "phosphorus",
    "potassium_percent": "potassium",
}

_TABLE_FILES = {
    "ml_output_types": "ml_output_types.csv",
    "fertilizer_composition": "fertilizer_composition.csv",
    "crop_fertilizer_doses": "crop_fertilizer_doses.csv",
    "crop_npk_requirements": "crop_npk_requirements.csv",
    "organic_alternatives": "organic_alternatives.csv",
    "land_unit_conversions": "land_unit_conversions.csv",
}

_REQUIRED_COLUMNS = {
    "ml_output_types": ["ml_output", "output_type"],
    "fertilizer_composition": [
        "fertilizer_name", "fertilizer_grade", "nitrogen", "phosphorus", "potassium",
    ],
    "crop_fertilizer_doses": [
        "crop_name", "fertilizer_name", "dose_min_kg_ha", "dose_max_kg_ha", "unit",
    ],
    "crop_npk_requirements": [
        "crop_name", "nitrogen_min", "nitrogen_max",
        "p2o5_min", "p2o5_max", "k2o_min", "k2o_max", "unit",
    ],
    "organic_alternatives": [
        "chemical_fertilizer", "chemical_npk_grade", "organic_alternative",
    ],
    "land_unit_conversions": ["unit_name", "unit_symbol", "to_hectare_factor"],
}

_NUMERIC_COLUMNS = {
    "fertilizer_composition": ["nitrogen", "phosphorus", "potassium"],
    "crop_fertilizer_doses": ["dose_min_kg_ha", "dose_max_kg_ha"],
    "crop_npk_requirements": [
        "nitrogen_min", "nitrogen_max", "p2o5_min", "p2o5_max", "k2o_min", "k2o_max",
    ],
    "land_unit_conversions": ["to_hectare_factor"],
}


def _normalise(df: pd.DataFrame, table: str) -> pd.DataFrame:
    """Cleans column names, drops junk columns, coerces numeric types."""
    df = df.copy()

    # Strip BOM / whitespace from headers, apply aliases
    df.columns = [str(c).replace("\ufeff", "").strip() for c in df.columns]
    df = df.rename(columns={c: _COLUMN_ALIASES.get(c.lower(), c) for c in df.columns})

    # Drop unnamed / fully empty columns (the organic_alternatives CSV quirk)
    drop = [
        c for c in df.columns
        if not c or str(c).lower().startswith("unnamed") or df[c].isna().all()
    ]
    if drop:
        df = df.drop(columns=drop)

    missing = [c for c in _REQUIRED_COLUMNS[table] if c not in df.columns]
    if missing:
        raise ValueError(f"Reference table '{table}' is missing columns: {missing}")

    for column in _NUMERIC_COLUMNS.get(table, []):
        df[column] = pd.to_numeric(df[column], errors="coerce")

    # Trim text columns so lookups are whitespace-safe
    for column in df.columns:
        if df[column].dtype == object:
            df[column] = df[column].astype(str).str.strip()

    return df


def load_from_csv(data_dir: Path) -> ReferenceData:
    """Loads all reference tables from the bundled CSV files."""
    frames = {}
    for table, filename in _TABLE_FILES.items():
        path = Path(data_dir) / filename
        if not path.exists():
            raise FileNotFoundError(f"Reference CSV not found: {path}")
        frames[table] = _normalise(pd.read_csv(path, encoding="utf-8-sig"), table)

    return ReferenceData(
        ml_output_df=frames["ml_output_types"],
        fertilizer_comp_df=frames["fertilizer_composition"],
        crop_dose_df=frames["crop_fertilizer_doses"],
        crop_npk_df=frames["crop_npk_requirements"],
        organic_df=frames["organic_alternatives"],
        land_conversion_df=frames["land_unit_conversions"],
        source="csv",
    )


def load_from_mysql(connection) -> ReferenceData:
    """Loads all reference tables from MySQL using an open DB-API connection."""
    frames = {}
    for table in _TABLE_FILES:
        with connection.cursor(dictionary=True) as cursor:
            cursor.execute(f"SELECT * FROM `{table}`")
            rows = cursor.fetchall()
        if not rows:
            raise ValueError(f"MySQL reference table '{table}' is empty.")
        frames[table] = _normalise(pd.DataFrame(rows), table)

    return ReferenceData(
        ml_output_df=frames["ml_output_types"],
        fertilizer_comp_df=frames["fertilizer_composition"],
        crop_dose_df=frames["crop_fertilizer_doses"],
        crop_npk_df=frames["crop_npk_requirements"],
        organic_df=frames["organic_alternatives"],
        land_conversion_df=frames["land_unit_conversions"],
        source="mysql",
    )


def load_reference_data(
    source: str, data_dir: Path, connection_factory: Optional[callable] = None
) -> ReferenceData:
    """
    Resolves the reference data according to REFERENCE_SOURCE.

    "mysql" -> MySQL only (raises if unavailable)
    "csv"   -> CSV only
    "auto"  -> MySQL first, CSV fallback
    """
    source = (source or "auto").strip().lower()

    if source == "csv":
        return load_from_csv(data_dir)

    if source in {"mysql", "auto"} and connection_factory is not None:
        connection = None
        try:
            connection = connection_factory()
            data = load_from_mysql(connection)
            logger.info("Reference data loaded from MySQL.")
            return data
        except Exception as exc:
            if source == "mysql":
                raise
            logger.warning("MySQL reference load failed (%s); falling back to CSV.", exc)
        finally:
            if connection is not None:
                try:
                    connection.close()
                except Exception:
                    pass

    if source == "mysql":
        raise RuntimeError("REFERENCE_SOURCE=mysql but no database connection is available.")

    logger.info("Reference data loaded from CSV.")
    return load_from_csv(data_dir)
