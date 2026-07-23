# -*- coding: utf-8 -*-
"""
==========================================================
AI Based Soil Nutrient Analysis and Recommendation System
Core ML + Recommendation Engine
==========================================================

This module is the production form of the original Colab
notebook (soil_nutrient_backend.py).

PRESERVED EXACTLY
-----------------
* Module 6  : Input validation rules and ranges
* Module 7  : RF primary / CatBoost secondary decision engine
* Module 8A : Lookup utilities
* Module 8B : Recommendation router
* Module 8C : DSS weighted Manhattan fallback (0.50 / 0.30 / 0.20)
* Module 9A : Nutrient status + MAINTENANCE_DOSE_FACTOR = 0.20
* Module 9B : Nutrient-wise recommendation builder
* Module 9C : +/- 5 kg practical application range
* Module 14 : Farmer-facing response builder

CHANGED FOR PRODUCTION (see INTEGRATION_NOTES.md)
-------------------------------------------------
* Colab drive mounting, pip install and input() blocks removed
* Module-level model loading replaced by an explicit load_engine()
* CSV reads replaced by an injectable reference-data provider
  (MySQL or CSV) -- identical column semantics
* Feature ordering bug fixed: CatBoost expects
  (..., Nitrogen, Potassium, Phosphorus) while Random Forest
  expects (..., Nitrogen, Phosphorus, Potassium)
* CatBoost predict() returns a 2-D array; now flattened safely
* Model confidence values are captured for internal storage

No agronomic values, thresholds, weights or formulas were changed.
"""

from __future__ import annotations

import warnings
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")

# ==========================================================
# CONFIGURATION CONSTANTS (unchanged from the notebook)
# ==========================================================

MAINTENANCE_DOSE_FACTOR = 0.20

# Practical application tolerance applied in Module 9C
APPLICATION_RANGE_KG = 5.0

# DSS weighted Manhattan distance weights (Module 8C)
DSS_WEIGHT_N = 0.50
DSS_WEIGHT_P = 0.30
DSS_WEIGHT_K = 0.20

# Numeric validation ranges (Module 6)
VALIDATION_RULES = {
    "Temperature": {"min": 0, "max": 50},
    "Humidity": {"min": 0, "max": 90},
    "Soil Moisture": {"min": 0, "max": 90},
    "Nitrogen": {"min": 0, "max": 600},
    "Phosphorus": {"min": 0, "max": 600},
    "Potassium": {"min": 0, "max": 600},
}


class EngineError(Exception):
    """Raised for any recoverable engine-level problem."""


class ValidationError(EngineError):
    """Raised when farmer input fails validation."""


# ==========================================================
# REFERENCE DATA CONTAINER
# ==========================================================


@dataclass
class ReferenceData:
    """
    Holds the six agronomic reference tables.

    Column names are normalised to the notebook's expectations:

        ml_output_types         : ml_output, output_type
        fertilizer_composition  : fertilizer_name, fertilizer_grade,
                                  nitrogen, phosphorus, potassium
        crop_fertilizer_doses   : crop_name, fertilizer_name,
                                  dose_min_kg_ha, dose_max_kg_ha, unit
        crop_npk_requirements   : crop_name, nitrogen_min, nitrogen_max,
                                  p2o5_min, p2o5_max, k2o_min, k2o_max, unit
        organic_alternatives    : chemical_fertilizer, chemical_npk_grade,
                                  organic_alternative
        land_unit_conversions   : unit_name, unit_symbol, to_hectare_factor
    """

    ml_output_df: pd.DataFrame
    fertilizer_comp_df: pd.DataFrame
    crop_dose_df: pd.DataFrame
    crop_npk_df: pd.DataFrame
    organic_df: pd.DataFrame
    land_conversion_df: pd.DataFrame
    source: str = "unknown"


# ==========================================================
# ENGINE
# ==========================================================


@dataclass
class SoilNutrientEngine:
    """
    Encapsulates the trained models, the label encoders and the
    reference tables. One instance is created at FastAPI startup
    and reused for every request.
    """

    rf_model: Any
    catboost_model: Any
    crop_encoder: Any
    soil_encoder: Any
    fertilizer_encoder: Any
    reference: ReferenceData

    # Resolved at construction time from the models themselves
    rf_features: List[str] = field(default_factory=list)
    catboost_features: List[str] = field(default_factory=list)

    # ------------------------------------------------------
    # Canonical feature name -> input key
    # ------------------------------------------------------
    _FEATURE_MAP = {
        "temperature": "temperature",
        "humidity": "humidity",
        "soilmoisture": "soil_moisture",
        "soiltype": "soil_encoded",
        "croptype": "crop_encoded",
        "nitrogen": "nitrogen",
        "phosphorus": "phosphorus",
        "potassium": "potassium",
    }

    _RF_DEFAULT_FEATURES = [
        "Temperature", "Humidity", "Soil Moisture", "Soil Type",
        "Crop Type", "Nitrogen", "Phosphorus", "Potassium",
    ]

    def __post_init__(self) -> None:
        self.rf_features = self._resolve_features(self.rf_model, "rf")
        self.catboost_features = self._resolve_features(self.catboost_model, "catboost")

    # ------------------------------------------------------
    # Feature-order resolution
    # ------------------------------------------------------

    @staticmethod
    def _resolve_features(model: Any, kind: str) -> List[str]:
        """
        Reads the exact feature order each model was trained with.

        This matters: the supplied CatBoost model was trained with
        Potassium before Phosphorus, while Random Forest was trained
        with Phosphorus before Potassium. Feeding both a single
        positional list silently swaps P and K for CatBoost.
        """
        names = getattr(model, "feature_names_in_", None)
        if names is None:
            names = getattr(model, "feature_names_", None)
        if names is None:
            return list(SoilNutrientEngine._RF_DEFAULT_FEATURES)
        return [str(n) for n in list(names)]

    @classmethod
    def _canonical(cls, feature_name: str) -> str:
        return "".join(ch for ch in str(feature_name).lower() if ch.isalnum())

    def _build_frame(self, features: List[str], values: Dict[str, float]) -> pd.DataFrame:
        """Builds a single-row DataFrame in the exact order a model expects."""
        row = {}
        for feature in features:
            key = self._FEATURE_MAP.get(self._canonical(feature))
            if key is None:
                raise EngineError(f"Unrecognised model feature '{feature}'.")
            row[feature] = values[key]
        return pd.DataFrame([row], columns=features)

    # ======================================================
    # MODULE 6 : INPUT VALIDATION
    # ======================================================

    def normalise_soil_type(self, soil_type: str) -> str:
        """Maps any capitalisation to the exact encoder class label."""
        lookup = {
            str(value).strip().lower(): value for value in self.soil_encoder.classes_
        }
        key = str(soil_type).strip().lower()
        if key not in lookup:
            raise ValidationError(
                f"Invalid Soil Type: {soil_type}. "
                f"Valid Soil Types: {list(self.soil_encoder.classes_)}"
            )
        return lookup[key]

    def normalise_crop_type(self, crop_type: str) -> str:
        """Maps any capitalisation to the exact encoder class label."""
        lookup = {
            str(value).strip().lower(): value for value in self.crop_encoder.classes_
        }
        key = str(crop_type).strip().lower()
        if key not in lookup:
            raise ValidationError(
                f"Invalid Crop Type: {crop_type}. "
                f"Valid Crop Types: {list(self.crop_encoder.classes_)}"
            )
        return lookup[key]

    def validate_input(
        self,
        temperature,
        humidity,
        soil_moisture,
        soil_type,
        crop_type,
        nitrogen,
        phosphorus,
        potassium,
    ) -> bool:
        """
        Validates every farmer input. Text inputs are validated
        case-insensitively (Loam = loam = LOAM).
        """
        numeric_values = {
            "Temperature": temperature,
            "Humidity": humidity,
            "Soil Moisture": soil_moisture,
            "Nitrogen": nitrogen,
            "Phosphorus": phosphorus,
            "Potassium": potassium,
        }

        for field_name, value in numeric_values.items():
            rule = VALIDATION_RULES[field_name]

            if value is None:
                raise ValidationError(f"{field_name} cannot be empty.")

            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValidationError(f"{field_name} must be numeric.")

            if value < rule["min"] or value > rule["max"]:
                raise ValidationError(
                    f"{field_name} must be between {rule['min']} and {rule['max']}."
                )

        self.normalise_soil_type(soil_type)
        self.normalise_crop_type(crop_type)
        return True

    # ======================================================
    # MODULE 7 : FERTILIZER PREDICTION
    # ======================================================

    def predict_fertilizer(
        self,
        temperature,
        humidity,
        soil_moisture,
        soil_type,
        crop_type,
        nitrogen,
        phosphorus,
        potassium,
    ) -> Dict[str, Any]:
        """
        Predicts the fertilizer class using both models.

        Decision strategy (unchanged):
            both agree      -> that prediction
            models disagree -> Random Forest wins
        """
        self.validate_input(
            temperature, humidity, soil_moisture, soil_type,
            crop_type, nitrogen, phosphorus, potassium,
        )

        soil_label = self.normalise_soil_type(soil_type)
        crop_label = self.normalise_crop_type(crop_type)

        values = {
            "temperature": float(temperature),
            "humidity": float(humidity),
            "soil_moisture": float(soil_moisture),
            "soil_encoded": int(self.soil_encoder.transform([soil_label])[0]),
            "crop_encoded": int(self.crop_encoder.transform([crop_label])[0]),
            "nitrogen": float(nitrogen),
            "phosphorus": float(phosphorus),
            "potassium": float(potassium),
        }

        # ---------- Random Forest (primary) ----------
        rf_frame = self._build_frame(self.rf_features, values)
        rf_index = int(np.ravel(self.rf_model.predict(rf_frame))[0])
        rf_prediction = str(self.fertilizer_encoder.inverse_transform([rf_index])[0])
        rf_confidence = self._confidence(self.rf_model, rf_frame, rf_index)

        # ---------- CatBoost (secondary validation) ----------
        cb_frame = self._build_frame(self.catboost_features, values)
        cb_index = int(np.ravel(self.catboost_model.predict(cb_frame))[0])
        cb_prediction = str(self.fertilizer_encoder.inverse_transform([cb_index])[0])
        cb_confidence = self._confidence(self.catboost_model, cb_frame, cb_index)

        # ---------- Decision engine ----------
        if rf_prediction == cb_prediction:
            final_prediction = rf_prediction
            decision = "Both Models Agreed"
        else:
            final_prediction = rf_prediction
            decision = "Random Forest Selected"

        return {
            "random_forest_prediction": rf_prediction,
            "catboost_prediction": cb_prediction,
            "final_prediction": final_prediction,
            "decision": decision,
            "rf_confidence": rf_confidence,
            "catboost_confidence": cb_confidence,
        }

    @staticmethod
    def _confidence(model: Any, frame: pd.DataFrame, class_index: int) -> Optional[float]:
        """Best-effort class probability; None if the model cannot provide one."""
        try:
            proba = np.ravel(model.predict_proba(frame))
            classes = list(getattr(model, "classes_", []))
            if classes and class_index in classes:
                return round(float(proba[classes.index(class_index)]), 4)
            if 0 <= class_index < len(proba):
                return round(float(proba[class_index]), 4)
        except Exception:
            return None
        return None

    # ======================================================
    # MODULE 8A : CORE LOOKUP UTILITIES
    # ======================================================

    @staticmethod
    def _match(df: pd.DataFrame, column: str, value: str) -> pd.DataFrame:
        target = str(value).strip().lower()
        return df.loc[df[column].astype(str).str.strip().str.lower() == target]

    def get_output_type(self, prediction: str) -> str:
        """Returns 'Physical Fertilizer' or 'Nutrient Dose'."""
        row = self._match(self.reference.ml_output_df, "ml_output", prediction)
        if row.empty:
            raise EngineError(f"Prediction '{prediction}' not found.")
        return str(row.iloc[0]["output_type"]).strip()

    def get_fertilizer_composition(self, fertilizer_name: str) -> Optional[Dict[str, Any]]:
        row = self._match(self.reference.fertilizer_comp_df, "fertilizer_name", fertilizer_name)
        if row.empty:
            return None
        record = row.iloc[0]
        return {
            "fertilizer_name": str(record["fertilizer_name"]).strip(),
            "grade": str(record["fertilizer_grade"]).strip(),
            "nitrogen": float(record["nitrogen"]),
            "phosphorus": float(record["phosphorus"]),
            "potassium": float(record["potassium"]),
        }

    def get_crop_fertilizer_dose(
        self, crop_name: str, fertilizer_name: str
    ) -> Optional[Dict[str, Any]]:
        df = self.reference.crop_dose_df
        crop_key = str(crop_name).strip().lower()
        fert_key = str(fertilizer_name).strip().lower()

        row = df.loc[
            (df["crop_name"].astype(str).str.strip().str.lower() == crop_key)
            & (df["fertilizer_name"].astype(str).str.strip().str.lower() == fert_key)
        ]
        if row.empty:
            return None
        record = row.iloc[0]
        return {
            "minimum": float(record["dose_min_kg_ha"]),
            "maximum": float(record["dose_max_kg_ha"]),
            "unit": str(record["unit"]).strip(),
        }

    def get_crop_requirement(self, crop_name: str) -> Dict[str, Any]:
        """Midpoint of each crop's min/max NPK requirement."""
        row = self._match(self.reference.crop_npk_df, "crop_name", crop_name)
        if row.empty:
            raise EngineError(f"Crop '{crop_name}' not found in crop requirement data.")
        record = row.iloc[0]
        return {
            "nitrogen": (float(record["nitrogen_min"]) + float(record["nitrogen_max"])) / 2,
            "phosphorus": (float(record["p2o5_min"]) + float(record["p2o5_max"])) / 2,
            "potassium": (float(record["k2o_min"]) + float(record["k2o_max"])) / 2,
            "unit": str(record["unit"]).strip(),
        }

    def get_organic_recommendation(self, recommendation: str) -> Optional[str]:
        """Organic alternative by fertilizer name, then by NPK grade."""
        match = self._match(self.reference.organic_df, "chemical_fertilizer", recommendation)
        if not match.empty:
            return str(match.iloc[0]["organic_alternative"]).strip()

        match = self._match(self.reference.organic_df, "chemical_npk_grade", recommendation)
        if not match.empty:
            return str(match.iloc[0]["organic_alternative"]).strip()

        return None

    def convert_to_hectare(self, area: float, unit: str) -> float:
        """Converts any supported land unit into hectares."""
        df = self.reference.land_conversion_df
        key = str(unit).strip().lower()

        row = df.loc[df["unit_name"].astype(str).str.strip().str.lower() == key]
        if row.empty:
            row = df.loc[df["unit_symbol"].astype(str).str.strip().str.lower() == key]
        if row.empty:
            raise ValidationError(f"Unknown land unit '{unit}'.")

        return float(area) * float(row.iloc[0]["to_hectare_factor"])

    def supported_land_units(self) -> List[Dict[str, Any]]:
        df = self.reference.land_conversion_df
        return [
            {
                "value": str(r["unit_name"]).strip().lower(),
                "label": str(r["unit_name"]).strip(),
                "symbol": str(r["unit_symbol"]).strip(),
                "to_hectare_factor": float(r["to_hectare_factor"]),
            }
            for _, r in df.iterrows()
        ]

    # ======================================================
    # MODULE 8B : RECOMMENDATION ROUTER
    # ======================================================

    def recommendation_router(self, crop_name: str, prediction: str) -> Dict[str, Any]:
        output_type = self.get_output_type(prediction)

        if output_type == "Physical Fertilizer":
            composition = self.get_fertilizer_composition(prediction)
            if composition is None:
                raise EngineError(f"Composition not found for '{prediction}'.")

            dose = self.get_crop_fertilizer_dose(crop_name, prediction)
            required = self.get_crop_requirement(crop_name)

            if dose is not None:
                return {
                    "route": "DIRECT",
                    "output_type": output_type,
                    "fertilizer": prediction,
                    "composition": composition,
                    "required_values": required,
                }

            return self.dss_fallback(
                crop_name=crop_name,
                prediction=prediction,
                required_values=required,
            )

        required = self.get_crop_requirement(crop_name)
        return {
            "route": "NUTRIENT",
            "output_type": output_type,
            "prediction": prediction,
            "required_values": required,
        }

    # ======================================================
    # MODULE 8C : DSS FALLBACK ENGINE
    # ======================================================

    def dss_fallback(
        self, crop_name: str, prediction: str, required_values: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Weighted Manhattan nearest-neighbour among fertilizers that
        actually have a dose for this crop.

            Score = 0.50*|dN| + 0.30*|dP| + 0.20*|dK|
        """
        predicted = self.get_fertilizer_composition(prediction)
        if predicted is None:
            raise EngineError(f"Composition not found for '{prediction}'.")

        best_match = None
        best_score = float("inf")
        best_composition = None

        for _, row in self.reference.fertilizer_comp_df.iterrows():
            fertilizer = str(row["fertilizer_name"]).strip()

            if fertilizer.lower() == str(prediction).strip().lower():
                continue

            if self.get_crop_fertilizer_dose(crop_name, fertilizer) is None:
                continue

            score = (
                DSS_WEIGHT_N * abs(predicted["nitrogen"] - float(row["nitrogen"]))
                + DSS_WEIGHT_P * abs(predicted["phosphorus"] - float(row["phosphorus"]))
                + DSS_WEIGHT_K * abs(predicted["potassium"] - float(row["potassium"]))
            )

            if score < best_score:
                best_score = score
                best_match = fertilizer
                best_composition = {
                    "fertilizer_name": fertilizer,
                    "grade": str(row["fertilizer_grade"]).strip(),
                    "nitrogen": float(row["nitrogen"]),
                    "phosphorus": float(row["phosphorus"]),
                    "potassium": float(row["potassium"]),
                }

        if best_match is None:
            raise EngineError(f"No suitable DSS fertilizer found for crop '{crop_name}'.")

        return {
            "route": "DSS",
            "output_type": "Physical Fertilizer",
            "fertilizer": best_match,
            "composition": best_composition,
            "required_values": required_values,
            "dss_score": round(best_score, 4),
        }

    # ======================================================
    # MODULE 8D : RECOMMENDATION BUILDER
    # ======================================================

    def build_recommendation(
        self, crop_name: str, prediction: str, nitrogen, phosphorus, potassium
    ) -> Dict[str, Any]:
        result = self.recommendation_router(crop_name=crop_name, prediction=prediction)
        organic = self.get_organic_recommendation(prediction)

        return {
            "route": result["route"],
            "output_type": result["output_type"],
            "prediction": prediction,
            "fertilizer": result.get("fertilizer"),
            "composition": result.get("composition"),
            "required_values": result["required_values"],
            "dss_score": result.get("dss_score"),
            "soil_values": {
                "nitrogen": float(nitrogen),
                "phosphorus": float(phosphorus),
                "potassium": float(potassium),
            },
            "organic_alternative": organic,
        }

    # ======================================================
    # MODULE 9A : NUTRIENT STATUS ENGINE
    # ======================================================

    @staticmethod
    def get_nutrient_status(current_value, required_value) -> str:
        current_value = float(current_value)
        required_value = float(required_value)

        if current_value < required_value:
            return "LOW"
        if current_value == required_value:
            return "SUFFICIENT"
        return "HIGH"

    def get_matching_fertilizers(self, nutrient_name: str) -> pd.DataFrame:
        """Fertilizers that actually supply the requested nutrient."""
        key = str(nutrient_name).strip().lower()
        df = self.reference.fertilizer_comp_df

        if key == "nitrogen":
            return df[df["nitrogen"] > 0].copy()
        if key == "phosphorus":
            return df[df["phosphorus"] > 0].copy()
        if key == "potassium":
            return df[df["potassium"] > 0].copy()

        raise EngineError("Invalid nutrient.")

    @staticmethod
    def calculate_quantity(
        minimum_dose: float, maximum_dose: float, land_hectare: float, status: str
    ) -> Optional[Dict[str, Any]]:
        minimum = minimum_dose * land_hectare
        maximum = maximum_dose * land_hectare

        if status == "LOW":
            return {"minimum": round(minimum, 2), "maximum": round(maximum, 2), "unit": "kg"}

        if status == "SUFFICIENT":
            return {
                "minimum": round(minimum * MAINTENANCE_DOSE_FACTOR, 2),
                "maximum": round(maximum * MAINTENANCE_DOSE_FACTOR, 2),
                "unit": "kg",
            }

        return None

    # ======================================================
    # MODULE 9B : NUTRIENT RECOMMENDATION ENGINE
    # ======================================================

    def build_nutrient_recommendation(
        self,
        nutrient_name: str,
        current_value,
        required_value,
        crop_name: str,
        land_size: float,
        land_unit: str,
    ) -> Dict[str, Any]:
        status = self.get_nutrient_status(current_value, required_value)
        hectare = self.convert_to_hectare(land_size, land_unit)

        if status == "HIGH":
            return {
                "nutrient": nutrient_name,
                "status": "HIGH",
                "recommended_fertilizers": [],
                "reason": f"{nutrient_name} level is already above crop requirement.",
                "organic_alternative": "Not Required",
            }

        fertilizer_df = self.get_matching_fertilizers(nutrient_name)
        recommendations: List[Dict[str, Any]] = []

        for _, row in fertilizer_df.iterrows():
            fertilizer = str(row["fertilizer_name"]).strip()

            dose = self.get_crop_fertilizer_dose(crop_name, fertilizer)
            if dose is None:
                continue

            quantity = self.calculate_quantity(
                minimum_dose=dose["minimum"],
                maximum_dose=dose["maximum"],
                land_hectare=hectare,
                status=status,
            )

            organic = self.get_organic_recommendation(fertilizer) or "Not Available"

            recommendations.append(
                {
                    "fertilizer": fertilizer,
                    "dose_per_hectare": {
                        "minimum": dose["minimum"],
                        "maximum": dose["maximum"],
                        "unit": dose["unit"],
                    },
                    "quantity": quantity,
                    "organic_alternative": organic,
                }
            )

        if status == "LOW":
            reason = f"{nutrient_name} is below crop requirement."
        else:
            reason = f"{nutrient_name} is sufficient. Maintenance fertilizer recommended."

        return {
            "nutrient": nutrient_name,
            "status": status,
            "recommended_fertilizers": recommendations,
            "reason": reason,
        }

    def generate_nutrient_recommendations(
        self,
        crop_name: str,
        soil_values: Dict[str, float],
        required_values: Dict[str, float],
        land_size: float,
        land_unit: str,
    ) -> Dict[str, Any]:
        nutrients = []
        for name, key in (
            ("Nitrogen", "nitrogen"),
            ("Phosphorus", "phosphorus"),
            ("Potassium", "potassium"),
        ):
            nutrients.append(
                self.build_nutrient_recommendation(
                    nutrient_name=name,
                    current_value=soil_values[key],
                    required_value=required_values[key],
                    crop_name=crop_name,
                    land_size=land_size,
                    land_unit=land_unit,
                )
            )

        return {
            "crop_name": crop_name,
            "land_details": {
                "land_size": land_size,
                "land_unit": land_unit,
                "land_in_hectare": round(self.convert_to_hectare(land_size, land_unit), 4),
            },
            "nutrient_recommendations": nutrients,
        }

    # ======================================================
    # MODULE 9C : FINAL RECOMMENDATION RESPONSE BUILDER
    # ======================================================

    def build_final_recommendation_response(
        self,
        crop_name: str,
        soil_values: Dict[str, float],
        required_values: Dict[str, float],
        land_size: float,
        land_unit: str,
    ) -> Dict[str, Any]:
        """
        Converts calculated quantities into a practical +/- 5 kg range.
        Example: 210.44 kg -> 205.44 kg to 215.44 kg
        """
        recommendation = self.generate_nutrient_recommendations(
            crop_name=crop_name,
            soil_values=soil_values,
            required_values=required_values,
            land_size=land_size,
            land_unit=land_unit,
        )

        final_output: Dict[str, Any] = {
            "crop_name": recommendation["crop_name"],
            "land_details": recommendation["land_details"],
            "nutrient_summary": [],
        }

        for nutrient in recommendation["nutrient_recommendations"]:
            nutrient_output: Dict[str, Any] = {
                "nutrient": nutrient["nutrient"],
                "status": nutrient["status"],
                "reason": nutrient["reason"],
                "recommendations": [],
            }

            if nutrient["status"] == "HIGH":
                nutrient_output["recommendations"] = []
                nutrient_output["message"] = "No fertilizer recommendation required."
            else:
                for fertilizer in nutrient["recommended_fertilizers"]:
                    quantity_data = fertilizer["quantity"]
                    if quantity_data is None:
                        continue

                    original_minimum = float(quantity_data["minimum"])
                    original_maximum = float(quantity_data["maximum"])

                    minimum_quantity = round(max(0, original_minimum - APPLICATION_RANGE_KG), 2)
                    maximum_quantity = round(original_maximum + APPLICATION_RANGE_KG, 2)

                    nutrient_output["recommendations"].append(
                        {
                            "fertilizer": fertilizer["fertilizer"],
                            "recommended_quantity": {
                                "minimum": minimum_quantity,
                                "maximum": maximum_quantity,
                                "unit": quantity_data.get("unit", "kg"),
                            },
                            "organic_alternative": fertilizer["organic_alternative"],
                        }
                    )

            final_output["nutrient_summary"].append(nutrient_output)

        return final_output

    # ======================================================
    # MODULE 14 : FARMER-FACING RESPONSE BUILDER
    # ======================================================

    @staticmethod
    def build_farmer_frontend_response(
        crop_name: str,
        nitrogen,
        phosphorus,
        potassium,
        temperature,
        humidity,
        soil_moisture,
        soil_type,
        land_size,
        land_unit,
        recommendation_result: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Farmer-facing view only.

        Internal ML prediction, routing, DSS details, confidence
        and the `reason` field are deliberately excluded.
        """
        frontend_response: Dict[str, Any] = {
            "soil_input_parameters": {
                "nitrogen": nitrogen,
                "phosphorus": phosphorus,
                "potassium": potassium,
                "temperature": temperature,
                "humidity": humidity,
                "soil_moisture": soil_moisture,
                "soil_type": soil_type,
                "crop_type": crop_name,
                "land_size": land_size,
                "land_unit": land_unit,
            },
            "analysis_result": {
                "crop": recommendation_result["crop_name"],
                "land": f"{land_size} {land_unit}",
                "land_in_hectare": recommendation_result["land_details"]["land_in_hectare"],
                "nutrient_analysis": [],
            },
        }

        for nutrient in recommendation_result["nutrient_summary"]:
            nutrient_result: Dict[str, Any] = {
                "nutrient": nutrient["nutrient"],
                "status": nutrient["status"],
                "recommendations": [],
            }

            for fertilizer in nutrient.get("recommendations", []):
                quantity = fertilizer["recommended_quantity"]
                quantity_range = (
                    f"{quantity['minimum']}\u2013{quantity['maximum']} {quantity['unit']}"
                )
                nutrient_result["recommendations"].append(
                    {
                        "fertilizer": fertilizer["fertilizer"],
                        "dosage": quantity_range,
                        "dosage_minimum": quantity["minimum"],
                        "dosage_maximum": quantity["maximum"],
                        "dosage_unit": quantity["unit"],
                        "organic_alternative": fertilizer.get("organic_alternative"),
                    }
                )

            if not nutrient_result["recommendations"]:
                nutrient_result["message"] = "No additional fertilizer required."

            frontend_response["analysis_result"]["nutrient_analysis"].append(nutrient_result)

        return frontend_response

    # ======================================================
    # FULL PIPELINE (used by the API layer)
    # ======================================================

    def run_analysis(
        self,
        crop_type: str,
        soil_type: str,
        nitrogen: float,
        phosphorus: float,
        potassium: float,
        temperature: float,
        humidity: float,
        soil_moisture: float,
        land_size: float,
        land_unit: str,
    ) -> Dict[str, Any]:
        """
        Runs the complete pipeline and returns both the farmer-facing
        payload and the internal payload (for MySQL storage only).
        """
        crop_name = self.normalise_crop_type(crop_type)
        soil_label = self.normalise_soil_type(soil_type)

        # Validate the land unit before any heavy work
        self.convert_to_hectare(land_size, land_unit)
        if float(land_size) <= 0:
            raise ValidationError("Land size must be greater than 0.")

        # STEP 1 : ML prediction
        prediction_result = self.predict_fertilizer(
            temperature=temperature,
            humidity=humidity,
            soil_moisture=soil_moisture,
            soil_type=soil_label,
            crop_type=crop_name,
            nitrogen=nitrogen,
            phosphorus=phosphorus,
            potassium=potassium,
        )
        final_prediction = prediction_result["final_prediction"]

        # STEP 2 : routing + recommendation object
        recommendation_object = self.build_recommendation(
            crop_name=crop_name,
            prediction=final_prediction,
            nitrogen=nitrogen,
            phosphorus=phosphorus,
            potassium=potassium,
        )

        # STEP 3 : final recommendation with practical ranges
        recommendation_result = self.build_final_recommendation_response(
            crop_name=crop_name,
            soil_values=recommendation_object["soil_values"],
            required_values=recommendation_object["required_values"],
            land_size=land_size,
            land_unit=land_unit,
        )

        # STEP 4 : farmer-facing view
        farmer_response = self.build_farmer_frontend_response(
            crop_name=crop_name,
            nitrogen=nitrogen,
            phosphorus=phosphorus,
            potassium=potassium,
            temperature=temperature,
            humidity=humidity,
            soil_moisture=soil_moisture,
            soil_type=soil_label,
            land_size=land_size,
            land_unit=land_unit,
            recommendation_result=recommendation_result,
        )

        return {
            "farmer_response": farmer_response,
            "internal": {
                "prediction_result": prediction_result,
                "recommendation_object": recommendation_object,
                "recommendation_result": recommendation_result,
                "crop_name": crop_name,
                "soil_type": soil_label,
            },
        }

    # ======================================================
    # OPTION LISTS FOR THE FRONTEND
    # ======================================================

    def supported_crops(self) -> List[Dict[str, str]]:
        """
        Encoder crops that are ALSO valid for the complete pipeline
        (they must have crop NPK requirement data and at least one
        crop-specific fertilizer dose). Options that would fail
        immediately after selection are never exposed.
        """
        options = []
        for label in self.crop_encoder.classes_:
            name = str(label).strip()
            try:
                self.get_crop_requirement(name)
            except EngineError:
                continue

            doses = self.reference.crop_dose_df
            has_dose = (
                doses["crop_name"].astype(str).str.strip().str.lower() == name.lower()
            ).any()
            if not has_dose:
                continue

            options.append({"value": name, "label": name})
        return options

    def supported_soil_types(self) -> List[Dict[str, str]]:
        return [
            {"value": str(label).strip(), "label": str(label).strip()}
            for label in self.soil_encoder.classes_
        ]
