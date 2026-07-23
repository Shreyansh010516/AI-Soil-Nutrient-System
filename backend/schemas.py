"""
Pydantic request/response schemas.

FIELD NAMING CONTRACT
---------------------
These names are used identically across the whole stack:

    HTML form name  ->  JS payload key  ->  Pydantic field
                    ->  engine argument ->  MySQL column

    crop_type       (not crop_name in the API surface; the engine
                     receives it as crop_name internally)
    soil_type
    nitrogen, phosphorus, potassium
    temperature, humidity, soil_moisture   (NOT "moisture")
    land_size                              (NOT "land_area")
    land_unit
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, EmailStr, Field, field_validator


# ==========================================================
# AUTH
# ==========================================================


class SignupRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    phone: Optional[str] = Field(default=None, max_length=20)
    password: str = Field(..., min_length=8, max_length=128)

    @field_validator("full_name")
    @classmethod
    def _clean_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Full name cannot be empty.")
        return value

    @field_validator("phone")
    @classmethod
    def _clean_phone(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        value = value.strip()
        return value or None


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


class UserResponse(BaseModel):
    user_id: int
    full_name: str
    email: str
    phone: Optional[str] = None
    created_at: Optional[datetime] = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse


# ==========================================================
# OPTIONS
# ==========================================================


class Option(BaseModel):
    value: str
    label: str


class LandUnitOption(BaseModel):
    value: str
    label: str
    symbol: str


# ==========================================================
# ANALYSIS REQUEST
# ==========================================================


class AnalysisRequest(BaseModel):
    """
    Ranges mirror the engine's Module 6 validation exactly.
    The backend re-validates everything regardless of these bounds.
    """

    crop_type: str = Field(..., min_length=1, max_length=30)
    soil_type: str = Field(..., min_length=1, max_length=50)

    nitrogen: float = Field(..., ge=0, le=600)
    phosphorus: float = Field(..., ge=0, le=600)
    potassium: float = Field(..., ge=0, le=600)

    temperature: float = Field(..., ge=0, le=50)
    humidity: float = Field(..., ge=0, le=90)
    soil_moisture: float = Field(..., ge=0, le=90)

    land_size: float = Field(..., gt=0, le=100000)
    land_unit: str = Field(..., min_length=1, max_length=20)

    farm_id: Optional[int] = None

    @field_validator("crop_type", "soil_type", "land_unit")
    @classmethod
    def _strip(cls, value: str) -> str:
        value = str(value).strip()
        if not value:
            raise ValueError("Value cannot be empty.")
        return value


# ==========================================================
# ANALYSIS RESPONSE (farmer facing only)
# ==========================================================


class RecommendationItem(BaseModel):
    fertilizer: str
    dosage: str
    dosage_minimum: Optional[float] = None
    dosage_maximum: Optional[float] = None
    dosage_unit: Optional[str] = "kg"
    organic_alternative: Optional[str] = None


class NutrientAnalysis(BaseModel):
    nutrient: str
    status: str
    recommendations: List[RecommendationItem] = []
    message: Optional[str] = None


class SoilInputParameters(BaseModel):
    nitrogen: float
    phosphorus: float
    potassium: float
    temperature: float
    humidity: float
    soil_moisture: float
    soil_type: str
    crop_type: str
    land_size: float
    land_unit: str


class AnalysisResultBody(BaseModel):
    crop: str
    land: str
    land_in_hectare: Optional[float] = None
    nutrient_analysis: List[NutrientAnalysis] = []


class AnalysisResponse(BaseModel):
    """
    Deliberately excludes: final ML prediction, RF/CatBoost outputs,
    confidences, DSS details, routing and the internal `reason` field.
    """

    analysis_id: int
    created_at: datetime
    saved: bool = True
    soil_input_parameters: SoilInputParameters
    analysis_result: AnalysisResultBody


# ==========================================================
# HISTORY
# ==========================================================


class HistoryListItem(BaseModel):
    analysis_id: int
    created_at: datetime
    crop_type: str
    soil_type: str
    land_size: float
    land_unit: str
    nitrogen_status: Optional[str] = None
    phosphorus_status: Optional[str] = None
    potassium_status: Optional[str] = None


class HistoryListResponse(BaseModel):
    total: int
    items: List[HistoryListItem]


class DeleteResponse(BaseModel):
    deleted: bool
    analysis_id: int


# ==========================================================
# HEALTH / ERROR
# ==========================================================


class HealthResponse(BaseModel):
    status: str
    app: str
    version: str
    engine: Dict[str, Any]
    database: str
    detail: Optional[str] = None


class ErrorResponse(BaseModel):
    detail: str
