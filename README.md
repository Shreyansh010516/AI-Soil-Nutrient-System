# AI Based Soil Nutrient Analysis and Fertilizer Recommendation System

A full-stack web application that analyses a farmer's soil test results and
returns nutrient-wise fertilizer recommendations with practical quantities and
organic alternatives.

```
Farmer
   |
   v
HTML + CSS + Vanilla JavaScript frontend
   |
   |  HTTP / JSON REST
   v
Python FastAPI
   |
   +---- Input validation
   +---- ML prediction (Random Forest + CatBoost)
   +---- Recommendation engine (DIRECT / DSS / NUTRIENT routing)
   +---- Quantity calculation (land-size aware)
   |
   v
MySQL
```

---

## Technology stack

| Layer     | Technology                                   |
|-----------|----------------------------------------------|
| Frontend  | HTML5, CSS3, Vanilla JavaScript (no framework)|
| Backend   | Python 3.10+, FastAPI                        |
| Database  | MySQL 8.x                                    |
| ML        | Random Forest + CatBoost, scikit-learn 1.6.1 |
| Auth      | JWT (PyJWT) with bcrypt password hashing     |

There is no React, TypeScript, Node backend, Firebase, Supabase or MongoDB
anywhere in the project.

---

## What the system does

1. Validates every farmer input (ranges, crop, soil type, land unit).
2. Runs the trained models to obtain an internal fertilizer class.
3. Compares soil N, P and K against the crop's actual requirement.
4. Assigns each nutrient a status: `LOW`, `SUFFICIENT` or `HIGH`.
5. Builds nutrient-wise fertilizer recommendations.
6. Scales every dose to the farmer's land size and unit.
7. Attaches an organic alternative to each fertilizer.
8. Saves the analysis to MySQL (including a flat ML retraining row).
9. Returns a clean farmer-facing response.

The internal ML prediction, model confidences, DSS scores and routing
information are stored in the database for project analysis but are **never**
shown in the farmer interface.

---

## Supported inputs

| Input          | Field name      | Range / source                        |
|----------------|-----------------|---------------------------------------|
| Crop Type      | `crop_type`     | 27 crops from the crop encoder        |
| Soil Type      | `soil_type`     | 12 types from the soil encoder        |
| Nitrogen       | `nitrogen`      | 0 – 600 kg/ha                         |
| Phosphorus     | `phosphorus`    | 0 – 600 kg/ha                         |
| Potassium      | `potassium`     | 0 – 600 kg/ha                         |
| Temperature    | `temperature`   | 0 – 50 °C                             |
| Humidity       | `humidity`      | 0 – 90 %                              |
| Soil Moisture  | `soil_moisture` | 0 – 90 %                              |
| Land Size      | `land_size`     | greater than 0                        |
| Land Unit      | `land_unit`     | hectare, acre, square meter           |

Crop and soil lists are served by the API directly from the trained label
encoders, so the dropdowns can never drift out of sync with the models.

pH, organic matter and soil texture appeared in the earlier prototype UI but
are **not** used by the finalised models, so they have been removed rather
than shown as inputs that do nothing.

---

## Quick start

```bash
# 1. Create the database and import the schema
mysql -u root -p < database/schema.sql

# 2. Configure the environment
cp .env.example .env
#    then edit .env: set DB_PASSWORD and JWT_SECRET

# 3. Install dependencies
pip install -r requirements.txt

# 4. Start the server
uvicorn backend.main:app --reload --port 8000

# 5. Open the application
#    http://127.0.0.1:8000
```

Full instructions, including how to serve the frontend separately, are in
**SETUP.md**.

---

## Project structure

```
AI_Soil_Nutrient_System/
├── frontend/
│   ├── index.html            landing page
│   ├── login.html            sign in
│   ├── signup.html           create account
│   ├── analysis.html         soil input form
│   ├── result.html           recommendation + printable report
│   ├── history.html          saved analyses
│   ├── css/                  style.css, pages.css (incl. print CSS)
│   ├── js/                   config, api, i18n, ui, page scripts
│   └── assets/               SVG artwork and favicon
│
├── backend/
│   ├── main.py               FastAPI app and all routes
│   ├── config.py             environment configuration
│   ├── database.py           MySQL pool, transactions
│   ├── schemas.py            Pydantic request/response models
│   ├── engine/
│   │   ├── soil_nutrient_engine.py   ML + recommendation logic
│   │   ├── reference_data.py         MySQL/CSV reference loader
│   │   └── loader.py                 model loading at startup
│   ├── services/
│   │   ├── auth_service.py           bcrypt + JWT
│   │   └── analysis_service.py       transactional persistence
│   ├── models/               trained models and encoders
│   └── data/                 reference CSVs (offline fallback)
│
├── database/
│   └── schema.sql            complete MySQL schema + seed data
│
├── .env.example
├── requirements.txt
├── README.md
├── SETUP.md
└── INTEGRATION_NOTES.md
```

---

## API endpoints

| Method   | Route                        | Auth | Purpose                        |
|----------|------------------------------|------|--------------------------------|
| `GET`    | `/api/health`                | no   | engine and database status     |
| `POST`   | `/api/auth/signup`           | no   | create an account              |
| `POST`   | `/api/auth/login`            | no   | sign in, returns a JWT         |
| `GET`    | `/api/auth/me`               | yes  | current user                   |
| `POST`   | `/api/auth/logout`           | yes  | sign out                       |
| `GET`    | `/api/options/crops`         | no   | 27 supported crops             |
| `GET`    | `/api/options/soil-types`    | no   | 12 supported soil types        |
| `GET`    | `/api/options/land-units`    | no   | supported land units           |
| `POST`   | `/api/analysis`              | yes  | run and save an analysis       |
| `GET`    | `/api/history`               | yes  | the user's saved analyses      |
| `GET`    | `/api/history/{id}`          | yes  | one saved analysis in full     |
| `DELETE` | `/api/history/{id}`          | yes  | delete a saved analysis        |

Interactive API documentation is available at `/api/docs` while the server
is running.

---

## Database tables

| Table                        | Purpose                                        |
|------------------------------|------------------------------------------------|
| `users`                      | farmer accounts (bcrypt hashes only)           |
| `farms`                      | optional farm records                          |
| `prediction_history`         | one row per analysis, inputs + internal ML data |
| `analysis_nutrient_results`  | three rows per analysis (N, P, K)              |
| `fertilizer_recommendations` | one row per recommended fertilizer             |
| `ml_retraining_dataset`      | flat, exportable ML dataset                    |
| `fertilizer_composition`     | reference: NPK percentages                     |
| `crop_fertilizer_doses`      | reference: per-crop dose ranges                |
| `crop_npk_requirements`      | reference: per-crop NPK requirements           |
| `ml_output_types`            | reference: prediction routing                  |
| `organic_alternatives`       | reference: organic substitutes                 |
| `land_unit_conversions`      | reference: land unit to hectare factors        |

Because one analysis can produce several fertilizers per nutrient,
recommendations are stored relationally rather than as one opaque string.

### ML retraining dataset

`ml_retraining_dataset` is an additional flat table written automatically
after every successful analysis, in the same transaction as the analysis
itself. It stores the exact values the farmer submitted (never normalised,
encoded or scaled) together with the decoded model prediction.

`is_verified` defaults to `0`. A model's own prediction is not scientifically
verified ground truth, so only rows that have been genuinely verified should
be used as supervised retraining labels. Export instructions are documented
at the bottom of `database/schema.sql`.

---

## Features

- Real authentication: bcrypt password hashing and JWT sessions
- Per-user history: the user id comes from the token, never from the client
- Searchable crop and soil pickers (bottom sheet on mobile, keyboard accessible)
- Bilingual interface: English and Hindi
- Responsive from 390 px phones to desktop
- Print-ready report with dedicated print CSS
- Clean error messages; no tracebacks, SQL errors or paths reach the browser

---

## Testing

The project was verified with an automated API suite (121 assertions) and a
Playwright browser suite (52 assertions) against a live database. See the
"Testing performed" section of `INTEGRATION_NOTES.md` for the full list,
including what could not be tested in the build environment.
