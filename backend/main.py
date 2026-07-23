"""
FastAPI application.

Endpoints
---------
    GET    /api/health

    POST   /api/auth/signup
    POST   /api/auth/login
    GET    /api/auth/me
    POST   /api/auth/logout

    GET    /api/options/crops
    GET    /api/options/soil-types
    GET    /api/options/land-units

    POST   /api/analysis

    GET    /api/history
    GET    /api/history/{analysis_id}
    DELETE /api/history/{analysis_id}

Error handling
--------------
Farmers see clean messages. Tracebacks, SQL errors, file paths and
credentials are logged server-side and never returned in a response.
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import Any, Dict, List, Optional

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.staticfiles import StaticFiles

from . import config, database, schemas
from .engine.loader import load_engine
from .engine.soil_nutrient_engine import EngineError, SoilNutrientEngine, ValidationError
from .services import analysis_service, auth_service

logging.basicConfig(
    level=logging.DEBUG if config.DEBUG else logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)
logger = logging.getLogger("soil_nutrient_api")

_engine: Optional[SoilNutrientEngine] = None
_engine_error: Optional[str] = None


# ==========================================================
# LIFESPAN
# ==========================================================


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _engine, _engine_error

    if not config.JWT_SECRET:
        logger.warning(
            "JWT_SECRET is empty. Authentication endpoints will fail until it is set in .env."
        )

    try:
        database.init_pool()
    except Exception as exc:
        logger.warning("MySQL pool not ready at startup: %s", exc)

    try:
        _engine = load_engine()
        logger.info("ML engine loaded successfully.")
    except Exception as exc:
        _engine_error = str(exc)
        logger.error("ML engine failed to load: %s", exc)

    yield
    logger.info("Shutting down.")


app = FastAPI(
    title=config.APP_NAME,
    version=config.APP_VERSION,
    docs_url="/api/docs",
    redoc_url=None,
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)


# ==========================================================
# DEPENDENCIES
# ==========================================================

security = HTTPBearer(auto_error=False)


def get_engine_or_503() -> SoilNutrientEngine:
    if _engine is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The analysis service is starting up or unavailable. Please try again shortly.",
        )
    return _engine


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> Dict[str, Any]:
    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Please sign in to continue.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        payload = auth_service.decode_access_token(credentials.credentials)
        user_id = int(payload["sub"])
    except (auth_service.AuthError, KeyError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc) if isinstance(exc, auth_service.AuthError) else "Invalid session.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    try:
        user = auth_service.get_user(user_id)
    except database.DatabaseUnavailable as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The database is temporarily unavailable. Please try again shortly.",
        ) from exc

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Your account is no longer active."
        )
    return user


# ==========================================================
# ERROR HANDLERS
# ==========================================================


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Turns 422 payloads into one clean, human sentence."""
    try:
        first = exc.errors()[0]
        field = ".".join(str(p) for p in first.get("loc", []) if p != "body") or "input"
        message = first.get("msg", "is invalid").replace("Value error, ", "")
        detail = f"{field.replace('_', ' ').title()}: {message}"
    except Exception:
        detail = "Some of the values you entered are not valid. Please review the form."

    return JSONResponse(status_code=422, content={"detail": detail})


@app.exception_handler(database.DatabaseUnavailable)
async def database_exception_handler(request: Request, exc: database.DatabaseUnavailable):
    logger.error("Database unavailable: %s", exc)
    return JSONResponse(
        status_code=503,
        content={"detail": "The database is temporarily unavailable. Please try again shortly."},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "Something went wrong on our side. Please try again."},
    )


# ==========================================================
# HEALTH
# ==========================================================


@app.get("/api/health", response_model=schemas.HealthResponse, tags=["system"])
def health():
    db_state = database.health_check()
    engine_state: Dict[str, Any] = {"loaded": _engine is not None}

    if _engine is not None:
        engine_state.update(
            {
                "crops": len(_engine.supported_crops()),
                "soil_types": len(_engine.supported_soil_types()),
                "reference_source": _engine.reference.source,
            }
        )
    elif _engine_error:
        engine_state["error"] = "Model artefacts could not be loaded."

    healthy = _engine is not None and db_state["database"] == "connected"
    return {
        "status": "ok" if healthy else "degraded",
        "app": config.APP_NAME,
        "version": config.APP_VERSION,
        "engine": engine_state,
        "database": db_state["database"],
        "detail": db_state.get("detail"),
    }


# ==========================================================
# AUTH
# ==========================================================


@app.post(
    "/api/auth/signup",
    response_model=schemas.TokenResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["auth"],
)
def signup(payload: schemas.SignupRequest):
    try:
        user = auth_service.create_user(
            full_name=payload.full_name,
            email=payload.email,
            phone=payload.phone,
            password=payload.password,
        )
    except auth_service.EmailAlreadyRegistered as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except auth_service.AuthError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    token, expires_in = auth_service.create_access_token(user["user_id"], user["email"])
    return {"access_token": token, "token_type": "bearer", "expires_in": expires_in, "user": user}


@app.post("/api/auth/login", response_model=schemas.TokenResponse, tags=["auth"])
def login(payload: schemas.LoginRequest):
    try:
        user = auth_service.authenticate(payload.email, payload.password)
    except auth_service.AuthError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc

    token, expires_in = auth_service.create_access_token(user["user_id"], user["email"])
    return {"access_token": token, "token_type": "bearer", "expires_in": expires_in, "user": user}


@app.get("/api/auth/me", response_model=schemas.UserResponse, tags=["auth"])
def me(user: Dict[str, Any] = Depends(get_current_user)):
    return user


@app.post("/api/auth/logout", tags=["auth"])
def logout(user: Dict[str, Any] = Depends(get_current_user)):
    # Stateless JWT: the client discards the token.
    return {"detail": "Signed out successfully."}


# ==========================================================
# OPTIONS
# ==========================================================


@app.get("/api/options/crops", response_model=List[schemas.Option], tags=["options"])
def crop_options(engine: SoilNutrientEngine = Depends(get_engine_or_503)):
    """Encoder crops that are valid for the COMPLETE pipeline."""
    return engine.supported_crops()


@app.get("/api/options/soil-types", response_model=List[schemas.Option], tags=["options"])
def soil_options(engine: SoilNutrientEngine = Depends(get_engine_or_503)):
    """Exact soil classes from soil_type_label_encoder.joblib."""
    return engine.supported_soil_types()


@app.get("/api/options/land-units", response_model=List[schemas.LandUnitOption], tags=["options"])
def land_unit_options(engine: SoilNutrientEngine = Depends(get_engine_or_503)):
    """Land units the conversion table actually supports."""
    return [
        {"value": u["value"], "label": u["label"], "symbol": u["symbol"]}
        for u in engine.supported_land_units()
    ]


# ==========================================================
# ANALYSIS
# ==========================================================


@app.post("/api/analysis", response_model=schemas.AnalysisResponse, tags=["analysis"])
def run_analysis(
    payload: schemas.AnalysisRequest,
    user: Dict[str, Any] = Depends(get_current_user),
    engine: SoilNutrientEngine = Depends(get_engine_or_503),
):
    """
    Runs validation -> ML prediction -> recommendation engine ->
    quantity calculation, saves everything to MySQL and returns the
    farmer-facing result only.
    """
    try:
        engine_output = engine.run_analysis(
            crop_type=payload.crop_type,
            soil_type=payload.soil_type,
            nitrogen=payload.nitrogen,
            phosphorus=payload.phosphorus,
            potassium=payload.potassium,
            temperature=payload.temperature,
            humidity=payload.humidity,
            soil_moisture=payload.soil_moisture,
            land_size=payload.land_size,
            land_unit=payload.land_unit,
        )
    except ValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except EngineError as exc:
        logger.error("Engine error: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="This combination could not be analysed. Please review your selections.",
        ) from exc

    request_data = payload.model_dump()
    farmer = engine_output["farmer_response"]

    # Automatic save: one analysis, one record. The Save button
    # confirms rather than inserting again (no duplicate rows).
    analysis_id = analysis_service.save_analysis(
        user_id=user["user_id"],
        request_data=request_data,
        engine_output=engine_output,
        farm_id=payload.farm_id,
    )

    saved = analysis_service.get_analysis(user["user_id"], analysis_id)
    if saved:
        return saved

    return {
        "analysis_id": analysis_id,
        "created_at": __import__("datetime").datetime.now(),
        "saved": True,
        "soil_input_parameters": farmer["soil_input_parameters"],
        "analysis_result": farmer["analysis_result"],
    }


# ==========================================================
# HISTORY
# ==========================================================


@app.get("/api/history", response_model=schemas.HistoryListResponse, tags=["history"])
def history(
    limit: int = 100,
    offset: int = 0,
    user: Dict[str, Any] = Depends(get_current_user),
):
    limit = max(1, min(int(limit), 200))
    offset = max(0, int(offset))
    return analysis_service.list_history(user["user_id"], limit=limit, offset=offset)


@app.get(
    "/api/history/{analysis_id}", response_model=schemas.AnalysisResponse, tags=["history"]
)
def history_detail(analysis_id: int, user: Dict[str, Any] = Depends(get_current_user)):
    record = analysis_service.get_analysis(user["user_id"], analysis_id)
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="That analysis could not be found."
        )
    return record


@app.delete(
    "/api/history/{analysis_id}", response_model=schemas.DeleteResponse, tags=["history"]
)
def history_delete(analysis_id: int, user: Dict[str, Any] = Depends(get_current_user)):
    deleted = analysis_service.delete_analysis(user["user_id"], analysis_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="That analysis could not be found."
        )
    return {"deleted": True, "analysis_id": analysis_id}


# ==========================================================
# STATIC FRONTEND (optional single-origin deployment)
# ==========================================================

if config.SERVE_FRONTEND and config.FRONTEND_DIR.exists():

    @app.get("/", include_in_schema=False)
    def index():
        return FileResponse(config.FRONTEND_DIR / "index.html")

    app.mount(
        "/", StaticFiles(directory=str(config.FRONTEND_DIR), html=True), name="frontend"
    )
    logger.info("Serving frontend from %s", config.FRONTEND_DIR)
