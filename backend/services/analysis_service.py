"""
Analysis persistence service.

Writes one completed analysis across four tables inside a SINGLE
transaction, so an analysis can never be half-saved:

    prediction_history          1 row
    analysis_nutrient_results   3 rows  (N, P, K)
    fertilizer_recommendations  0..n rows
    ml_retraining_dataset       1 row   (flat, exportable)

It also reads history back and rebuilds the exact farmer-facing
payload from the normalised tables.
"""

from __future__ import annotations

import json
import logging
from typing import Any, Dict, List, Optional

from .. import database

logger = logging.getLogger(__name__)

_NUTRIENT_KEYS = {"Nitrogen": "nitrogen", "Phosphorus": "phosphorus", "Potassium": "potassium"}


# ==========================================================
# SAVE
# ==========================================================


def save_analysis(
    user_id: int,
    request_data: Dict[str, Any],
    engine_output: Dict[str, Any],
    farm_id: Optional[int] = None,
) -> int:
    """
    Persists a completed analysis. Returns the new prediction_id.

    Everything below happens in one transaction; any failure rolls
    the whole analysis back rather than leaving orphan rows.
    """
    farmer = engine_output["farmer_response"]
    internal = engine_output["internal"]

    prediction = internal["prediction_result"]
    recommendation_object = internal["recommendation_object"]
    recommendation_result = internal["recommendation_result"]

    land_details = recommendation_result["land_details"]
    nutrient_summary = recommendation_result["nutrient_summary"]
    required_values = recommendation_object["required_values"]
    soil_values = recommendation_object["soil_values"]

    status_by_nutrient = {n["nutrient"]: n["status"] for n in nutrient_summary}

    # Flat list of every recommended fertilizer, de-duplicated but order-preserving
    flat_fertilizers: List[str] = []
    for nutrient in farmer["analysis_result"]["nutrient_analysis"]:
        for rec in nutrient.get("recommendations", []):
            if rec["fertilizer"] not in flat_fertilizers:
                flat_fertilizers.append(rec["fertilizer"])

    retrain_json = {
        nutrient["nutrient"]: [
            {
                "fertilizer": rec["fertilizer"],
                "dosage": rec["dosage"],
                "organic_alternative": rec.get("organic_alternative"),
            }
            for rec in nutrient.get("recommendations", [])
        ]
        for nutrient in farmer["analysis_result"]["nutrient_analysis"]
    }

    with database.transaction() as connection:
        with connection.cursor() as cursor:
            # ---------- 1. prediction_history ----------
            cursor.execute(
                """
                INSERT INTO prediction_history (
                    user_id, farm_id,
                    crop_name, soil_type,
                    nitrogen, phosphorus, potassium,
                    temperature, humidity, soil_moisture,
                    land_size, land_unit, converted_land_area_hectare,
                    random_forest_prediction, catboost_prediction, final_prediction,
                    rf_confidence, catboost_confidence, model_decision,
                    recommendation_route, dss_score,
                    nitrogen_status, phosphorus_status, potassium_status
                ) VALUES (
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
                )
                """,
                (
                    user_id,
                    farm_id,
                    internal["crop_name"],
                    internal["soil_type"],
                    request_data["nitrogen"],
                    request_data["phosphorus"],
                    request_data["potassium"],
                    request_data["temperature"],
                    request_data["humidity"],
                    request_data["soil_moisture"],
                    request_data["land_size"],
                    request_data["land_unit"],
                    land_details["land_in_hectare"],
                    prediction["random_forest_prediction"],
                    prediction["catboost_prediction"],
                    prediction["final_prediction"],
                    prediction.get("rf_confidence"),
                    prediction.get("catboost_confidence"),
                    prediction.get("decision"),
                    recommendation_object.get("route"),
                    recommendation_object.get("dss_score"),
                    status_by_nutrient.get("Nitrogen"),
                    status_by_nutrient.get("Phosphorus"),
                    status_by_nutrient.get("Potassium"),
                ),
            )
            prediction_id = cursor.lastrowid

            # ---------- 2 + 3. nutrient results and fertilizers ----------
            for order, nutrient in enumerate(nutrient_summary):
                name = nutrient["nutrient"]
                key = _NUTRIENT_KEYS.get(name)

                cursor.execute(
                    """
                    INSERT INTO analysis_nutrient_results (
                        prediction_id, nutrient, status,
                        current_value, required_value, message, display_order
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        prediction_id,
                        name,
                        nutrient["status"],
                        soil_values.get(key),
                        required_values.get(key),
                        nutrient.get("message"),
                        order,
                    ),
                )
                nutrient_result_id = cursor.lastrowid

                farmer_nutrient = next(
                    (
                        n
                        for n in farmer["analysis_result"]["nutrient_analysis"]
                        if n["nutrient"] == name
                    ),
                    {"recommendations": []},
                )

                for rec_order, rec in enumerate(farmer_nutrient.get("recommendations", [])):
                    cursor.execute(
                        """
                        INSERT INTO fertilizer_recommendations (
                            nutrient_result_id, prediction_id, fertilizer_name,
                            dose_min_kg, dose_max_kg, dose_unit,
                            dosage_display, organic_alternative, display_order
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                        """,
                        (
                            nutrient_result_id,
                            prediction_id,
                            rec["fertilizer"],
                            rec.get("dosage_minimum"),
                            rec.get("dosage_maximum"),
                            rec.get("dosage_unit", "kg"),
                            rec["dosage"],
                            rec.get("organic_alternative"),
                            rec_order,
                        ),
                    )

            # ---------- 4. ml_retraining_dataset ----------
            # Raw, unencoded feature values; decoded prediction label;
            # is_verified stays 0 because a model prediction is not
            # verified ground truth.
            cursor.execute(
                """
                INSERT INTO ml_retraining_dataset (
                    prediction_id, user_id,
                    nitrogen, phosphorus, potassium,
                    temperature, humidity, soil_moisture,
                    soil_type, crop_type, land_size, land_unit,
                    final_prediction, random_forest_prediction,
                    catboost_prediction, model_decision,
                    recommended_fertilizers, recommended_fertilizers_json,
                    nitrogen_status, phosphorus_status, potassium_status,
                    is_verified
                ) VALUES (
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, 0
                )
                """,
                (
                    prediction_id,
                    user_id,
                    request_data["nitrogen"],
                    request_data["phosphorus"],
                    request_data["potassium"],
                    request_data["temperature"],
                    request_data["humidity"],
                    request_data["soil_moisture"],
                    internal["soil_type"],
                    internal["crop_name"],
                    request_data["land_size"],
                    request_data["land_unit"],
                    prediction["final_prediction"],
                    prediction["random_forest_prediction"],
                    prediction["catboost_prediction"],
                    prediction.get("decision"),
                    ", ".join(flat_fertilizers) if flat_fertilizers else None,
                    json.dumps(retrain_json, ensure_ascii=False),
                    status_by_nutrient.get("Nitrogen"),
                    status_by_nutrient.get("Phosphorus"),
                    status_by_nutrient.get("Potassium"),
                ),
            )

    logger.info("Analysis %s saved for user %s.", prediction_id, user_id)
    return prediction_id


# ==========================================================
# READ
# ==========================================================


def list_history(user_id: int, limit: int = 100, offset: int = 0) -> Dict[str, Any]:
    total_row = database.query_one(
        "SELECT COUNT(*) AS total FROM prediction_history WHERE user_id = %s", (user_id,)
    )
    rows = database.query_all(
        """
        SELECT prediction_id, created_at, crop_name, soil_type,
               land_size, land_unit,
               nitrogen_status, phosphorus_status, potassium_status
        FROM prediction_history
        WHERE user_id = %s
        ORDER BY created_at DESC, prediction_id DESC
        LIMIT %s OFFSET %s
        """,
        (user_id, int(limit), int(offset)),
    )

    return {
        "total": int(total_row["total"]) if total_row else 0,
        "items": [
            {
                "analysis_id": r["prediction_id"],
                "created_at": r["created_at"],
                "crop_type": r["crop_name"],
                "soil_type": r["soil_type"],
                "land_size": float(r["land_size"]),
                "land_unit": r["land_unit"],
                "nitrogen_status": r["nitrogen_status"],
                "phosphorus_status": r["phosphorus_status"],
                "potassium_status": r["potassium_status"],
            }
            for r in rows
        ],
    }


def get_analysis(user_id: int, analysis_id: int) -> Optional[Dict[str, Any]]:
    """
    Rebuilds the complete farmer-facing payload from the normalised
    tables. Ownership is enforced in the WHERE clause, so one farmer
    can never read another's analysis.
    """
    header = database.query_one(
        """
        SELECT * FROM prediction_history
        WHERE prediction_id = %s AND user_id = %s
        """,
        (analysis_id, user_id),
    )
    if not header:
        return None

    nutrients = database.query_all(
        """
        SELECT nutrient_result_id, nutrient, status, message, display_order
        FROM analysis_nutrient_results
        WHERE prediction_id = %s
        ORDER BY display_order, nutrient_result_id
        """,
        (analysis_id,),
    )

    recommendations = database.query_all(
        """
        SELECT nutrient_result_id, fertilizer_name, dose_min_kg, dose_max_kg,
               dose_unit, dosage_display, organic_alternative, display_order
        FROM fertilizer_recommendations
        WHERE prediction_id = %s
        ORDER BY nutrient_result_id, display_order, recommendation_id
        """,
        (analysis_id,),
    )

    grouped: Dict[int, List[Dict[str, Any]]] = {}
    for rec in recommendations:
        grouped.setdefault(rec["nutrient_result_id"], []).append(
            {
                "fertilizer": rec["fertilizer_name"],
                "dosage": rec["dosage_display"],
                "dosage_minimum": float(rec["dose_min_kg"]) if rec["dose_min_kg"] is not None else None,
                "dosage_maximum": float(rec["dose_max_kg"]) if rec["dose_max_kg"] is not None else None,
                "dosage_unit": rec["dose_unit"],
                "organic_alternative": rec["organic_alternative"],
            }
        )

    nutrient_analysis = []
    for nutrient in nutrients:
        items = grouped.get(nutrient["nutrient_result_id"], [])
        entry: Dict[str, Any] = {
            "nutrient": nutrient["nutrient"],
            "status": nutrient["status"],
            "recommendations": items,
        }
        if not items:
            entry["message"] = nutrient["message"] or "No additional fertilizer required."
        nutrient_analysis.append(entry)

    return {
        "analysis_id": header["prediction_id"],
        "created_at": header["created_at"],
        "saved": True,
        "soil_input_parameters": {
            "nitrogen": float(header["nitrogen"]),
            "phosphorus": float(header["phosphorus"]),
            "potassium": float(header["potassium"]),
            "temperature": float(header["temperature"]),
            "humidity": float(header["humidity"]),
            "soil_moisture": float(header["soil_moisture"]),
            "soil_type": header["soil_type"],
            "crop_type": header["crop_name"],
            "land_size": float(header["land_size"]),
            "land_unit": header["land_unit"],
        },
        "analysis_result": {
            "crop": header["crop_name"],
            "land": f"{float(header['land_size']):g} {header['land_unit']}",
            "land_in_hectare": (
                float(header["converted_land_area_hectare"])
                if header["converted_land_area_hectare"] is not None
                else None
            ),
            "nutrient_analysis": nutrient_analysis,
        },
    }


def delete_analysis(user_id: int, analysis_id: int) -> bool:
    """
    Deletes an analysis the user owns.

    Child rows in analysis_nutrient_results and
    fertilizer_recommendations cascade automatically. The
    ml_retraining_dataset row is intentionally RETAINED (its FK is
    ON DELETE SET NULL) so the research dataset is not silently
    destroyed when a farmer tidies up their history.
    """
    with database.transaction() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "DELETE FROM prediction_history WHERE prediction_id = %s AND user_id = %s",
                (analysis_id, user_id),
            )
            return cursor.rowcount > 0
