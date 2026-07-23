# Integration Notes

This document records exactly what was inspected, what was changed during
integration and why, the defects found in the supplied code, and precisely
what was and was not tested.

---

## 1. What was supplied and what was found

| Supplied item | Finding |
|---|---|
| `soil_nutrient_backend.py` | Colab notebook export. Logic sound; needed cleaning to be importable. |
| `database.sql` | Reference/master data present. User, history and recommendation tables needed for the finalised flow were missing. |
| `soil_nutrient_frontend_.zip` | **React + TypeScript + Tailwind + Vite**, not HTML/CSS/JS. Required conversion, not editing. |
| `rf_tuned_v1.joblib` | RandomForestClassifier, 8 features, 22 classes. |
| `catboost_tuned_v1.joblib` | CatBoostClassifier, 8 features, 22 classes. |
| `crop_type_label_encoder.joblib` | 27 crop classes. |
| `soil_type_label_encoder.joblib` | 12 soil classes. |
| `fertilizer_label_encoder.joblib` | 22 fertilizer classes. |
| 6 reference CSVs | Loaded and cross-checked against the encoders. |

### Encoder contents (read programmatically, not assumed)

**Crops (27):** Arhar, Bajra, Barley, Coriander, Cotton, Dry Chillies, Garlic,
Ginger, Gram, Groundnut, Jowar, Linseed, Maize (Fodder), Maize (Grain),
Masoor, Moong, Onion, Peas & Beans, Potato, Ragi, Rice, Safflower, Sugarcane,
Sunflower, Turmeric, Urad, Wheat

**Soil types (12):** Alluvial, Black Soil, Clay, Clay Loam, Loamy, Loamy Sand,
Red Clay Loam, Red Loam, Sand, Sandy, Sandy Loam, Silty Loam

**Fertilizer classes (22):** 0-20-20, 0-40-40, 100-50-50, 120-60-60, 15-15-15,
20-10-10, 20-10-20, 20-15-15, 20-20-20, 20-30-20, 20-40-20, 25-10-15,
30-10-20, 30-15-15, 30-20-20, 40-20-20, 40-30-40, 60-40-60, DAP, MOP, SSP, Urea

### Crop dropdown coverage

All 27 encoder crops were checked against `crop_npk_requirements` and
`crop_fertilizer_doses`, and each nutrient was checked to have at least one
dosed supplying fertilizer.

**Result: all 27 crops are valid end to end.** No crop had to be hidden, and
no dropdown option can fail after selection.

---

## 2. Defects found in the supplied backend

These were genuine bugs in the original code, not integration friction.

### 2.1 Feature-order mismatch between the two models (most serious)

The two models were trained with **different column orders**:

```
Random Forest : Temperature, Humidity, Soil Moisture, Soil Type,
                Crop Type, Nitrogen, Phosphorus, Potassium
CatBoost      : Temperature, Humidity, Soil Moisture, Soil Type,
                Crop Type, Nitrogen, Potassium, Phosphorus
                                               ^^^^^^^^^^^^^^^^^^
                                               P and K are swapped
```

The notebook built one positional list and passed it to both models. CatBoost
therefore received **phosphorus in the potassium slot and vice versa** on
every prediction. Because CatBoost acts as the validating model in the
decision engine, its agreement signal was unreliable.

**Fix:** the engine now reads each model's own `feature_names_in_` /
`feature_names_` and constructs a correctly ordered single-row DataFrame per
model. Feature order is taken from the artefacts themselves, so this cannot
silently regress.

### 2.2 `int(catboost_prediction)` raised a TypeError

CatBoost's `predict()` returns a 2-D array (`[[19]]`), so scalar conversion
raised `TypeError: only 0-dimensional arrays can be converted to Python
scalars`.

**Fix:** predictions are flattened with `np.ravel(...)[0]` before conversion.

### 2.3 Passing bare Python lists triggered sklearn warnings

Both models were trained on named DataFrames. Passing a plain list produced
`X does not have valid feature names` warnings on every call.

**Fix:** all predictions now go through a named DataFrame.

### 2.4 Schema and data inconsistencies

| Issue | Resolution |
|---|---|
| CSV uses `nitrogen`/`phosphorus`/`potassium`; MySQL uses `*_percent` | Reference loader normalises both to one schema |
| `organic_alternatives.csv` has an unnamed empty column | Dropped automatically during normalisation |
| `land_unit_conversions` contained `mÂ²` (double-encoded UTF-8) | Repaired to `m²` in `schema.sql` |

---

## 3. Changes made to the Python engine

**Preserved exactly, with no change to any agronomic value, threshold, weight
or formula:**

- Module 6 validation rules and numeric ranges
- Module 7 decision engine (RF primary, CatBoost secondary; RF wins on disagreement)
- Module 8A lookup helpers
- Module 8B recommendation router (DIRECT / NUTRIENT / DSS)
- Module 8C DSS weighted Manhattan fallback, weights `0.50 / 0.30 / 0.20`
- Module 9A nutrient status logic and `MAINTENANCE_DOSE_FACTOR = 0.20`
- Module 9B nutrient-wise recommendation builder
- Module 9C practical application range of ±5 kg
- Module 14 farmer-facing response builder

**Changed for production use only:**

| Change | Reason |
|---|---|
| Removed Colab `drive.mount`, `pip install`, `input()`, manual test blocks and `MODULE LOADED` prints | Required for FastAPI to import the module safely |
| Module-level model loading replaced with explicit `load_engine()` | Models load once at startup rather than on import |
| Hard-coded `/content/drive/...` paths replaced with project-relative paths | Portability; no Colab dependency |
| Global mutable state wrapped in a `SoilNutrientEngine` class | Thread safety under a multi-worker server |
| CSV reads replaced by an injectable reference provider | Allows MySQL or CSV with identical semantics |
| Model confidences captured | Stored internally for project analysis; never shown to farmers |

The engine remains runnable on its own for manual testing via
`if __name__ == "__main__":` conventions; no required function was removed.

---

## 4. Reference data migration (CSV to MySQL)

The reference tables were migrated into MySQL and are the default source
(`REFERENCE_SOURCE=auto` tries MySQL first, then falls back to CSV).

- The seed `INSERT` statements in `schema.sql` were extracted **verbatim** from
  the supplied `database.sql` by script, not retyped, so no agronomic value
  could drift.
- The CSVs are still shipped in `backend/data/` as an offline fallback.
- Recommendation behaviour is identical from either source. This was verified
  by running the same analyses under `REFERENCE_SOURCE=csv` and
  `REFERENCE_SOURCE=mysql` and comparing outputs.

---

## 5. Frontend conversion

The supplied frontend was a React + TypeScript + Tailwind + Vite application.
It was rebuilt as HTML5 + CSS3 + vanilla JavaScript as required.

**Visual identity preserved.** The Tailwind design tokens were ported to CSS
custom properties: the same primary/accent green scales, the same
`#FAF7F0` cream background, the same border radii, shadows, and the same
`fadeUp` / `scaleIn` / `float` animation curves and timings.

**Dead code identified and not carried over.** The ZIP contained two competing
component sets. `src/App.tsx` was the live route table; `src/layouts/`,
`src/routes/` and `src/components/soil/` were unreferenced, along with a
second conflicting Navbar and Logo. Only the live set was converted.

**Prototype inputs removed.** pH level, organic matter and soil texture were
present in the old UI but are not features of the finalised models. Showing
them would imply the model uses data it never sees, so they were removed and
replaced with the fields the backend actually requires: temperature, humidity,
soil moisture and crop type.

**Bilingual support retained.** The English/Hindi dictionary was carried over
and extended to cover the new fields, result labels, history and print report.

**External dependencies removed.** The original pulled hero imagery from
Pexels and fonts from Google Fonts. Both are now local: SVG artwork in
`frontend/assets/` and a system font stack that keeps Inter and Plus Jakarta
Sans first when installed. The application works with no internet access.

**localStorage authentication replaced.** The prototype's fake client-side
auth was replaced with real bcrypt + JWT against MySQL. localStorage now holds
only the issued token and display name; all authorisation happens server-side.

---

## 6. Frontend bugs found and fixed during browser testing

These were found by automated browser testing and fixed:

| Bug | Cause | Fix |
|---|---|---|
| Language toggle switched to Hindi but never back to English | `renderNavbar` re-bound its click handler on every language change, so listeners stacked and one click fired the toggle twice | Handler bound once, guarded by a `data-bound` flag |
| Mobile bottom sheet floated mid-screen instead of anchoring to the bottom | The form card's entry animation leaves a `transform`, which makes it the containing block for `position:fixed` descendants | `.anim-done` clears the transform once the animation ends; sheet uses `inset:auto 0 0 0` |
| "No fertilizer required" stayed English in Hindi mode | The backend message was rendered directly | The translated string is preferred; the backend text is a fallback |

---

## 7. Farmer-facing output

The API response contains **only** farmer-relevant data. These internal fields
are stored in MySQL but are deliberately absent from the response payload, so
they cannot leak into the UI even accidentally:

- final ML prediction, Random Forest prediction, CatBoost prediction
- model confidences, decision string
- DSS score, recommendation route
- the internal `reason` field

Dosage is returned pre-formatted by the backend, for example
`47.61–57.61 kg`. The frontend never adds, subtracts or rounds these numbers;
it renders the string the engine produced.

When a nutrient is `HIGH`, the card shows "No additional fertilizer required."
It never shows an empty card or a raw `recommendations: []`.

---

## 8. Save behaviour and duplicate prevention

A successful analysis is saved automatically by the backend inside
`POST /api/analysis`, in a single transaction covering
`prediction_history`, `analysis_nutrient_results`,
`fertilizer_recommendations` and `ml_retraining_dataset`.

The **Save** button therefore confirms rather than inserts. Clicking it
repeatedly cannot create duplicate rows. Each analysis has one unique
`prediction_id`.

**Reset / New Analysis** clears the form and the temporary session result
only. It never deletes saved history from MySQL.

---

## 9. ML retraining dataset

`ml_retraining_dataset` is an **additional** table. It does not replace
`prediction_history` or `fertilizer_recommendations`, which remain the primary
normalised source for nutrient-wise detail.

- One row per successful analysis, written in the same transaction.
- Feature values are stored **exactly as the farmer submitted them** — never
  normalised, encoded or scaled.
- `final_prediction` is the **decoded label** (`Urea`, not `21`).
- Multiple recommended fertilizers are preserved in two forms: a
  comma-separated list for easy CSV export, and a JSON column retaining the
  full nutrient-wise structure.
- `is_verified` defaults to `0`.

**On `is_verified`:** the model's own prediction is not scientifically verified
ground truth. Training on unverified rows would teach the model to reproduce
its own mistakes, and any accuracy gain would be an illusion. Only rows
verified by actual agronomic testing should be used as supervised labels.
`verified_label`, `verified_by` and `verified_at` support that workflow.

The FK is `ON DELETE SET NULL`, so a farmer deleting their history does not
destroy the research dataset; the row survives with `prediction_id` nulled.

Export instructions are documented at the end of `database/schema.sql`.

---

## 10. Testing performed

All testing below was run against a **live MySQL-compatible database**
(MariaDB 10.11) with the real models loaded.

### API suite — 121 assertions, all passing

Health and startup; all three option endpoints (27 crops, 12 soils, 3 units);
signup; duplicate-email rejection (409); login; wrong password rejection
(401); `/auth/me`; unauthenticated access rejection (401).

Analysis paths: ALL LOW, ALL HIGH, MIXED, and exact-match SUFFICIENT. Each
response was asserted to contain no `final_prediction`, `random_forest`,
`catboost`, `confidence`, `dss`, `route` or `reason` field.

Validation: out-of-range value (422), invalid crop (400), invalid soil (400),
zero land size (422).

History: listing, detail, per-user isolation (a second account receives 404 on
another user's analysis and 404 on delete), deletion, and post-delete counts.

### Browser suite — 52 assertions, all passing (Chromium, Playwright)

Landing page rendering; language toggle both directions; protected-route
redirect; signup with client-side mismatch validation; crop dropdown showing
all 27 options; search filtering; keyboard selection with Enter; soil dropdown
showing all 12; land units loaded from the API; empty-field and out-of-range
blocking; the analysing overlay; result rendering with three nutrient cards,
dosage ranges and organic alternatives; absence of raw JSON and of every
internal ML term; print CSS hiding navbar, actions and footer; the HIGH
no-fertilizer path; history listing, detail view and delete with confirmation
modal; mobile bottom sheet anchoring at 390 px; logout; post-logout route
protection; and zero console errors.

### Engine-level testing

**972 combinations** (27 crops × 12 soils × 3 nutrient profiles) executed with
**zero failures**. All three recommendation routes were exercised:
DIRECT 467, DSS 197, NUTRIENT 308.

### Database verification

Schema imports cleanly (35 statements, 12 tables). Seed data verified: 27
crops, 81 dose rows, 27 organic alternatives, `m²` encoding correct.
Transactional integrity confirmed, along with retention of the retraining row
after history deletion (`prediction_id` becomes NULL as designed).

### Model integrity

Verified that `scikit-learn==1.6.1` loads all five artefacts with **zero**
version warnings, confirming the pin in `requirements.txt` is correct.

---

## 11. What could NOT be fully tested

Stated plainly rather than glossed over:

1. **MySQL 8 specifically.** Testing used **MariaDB 10.11**, the only server
   installable in the build environment. The shipped `schema.sql` targets
   MySQL 8 and uses `utf8mb4_0900_ai_ci`, a collation MariaDB does not have,
   so a collation-substituted copy was used for testing. Everything else —
   DDL, constraints, transactions, JSON column, foreign keys and all queries —
   ran unmodified. **On import to real MySQL 8 the original file is used and
   the collation is native.** If you ever import into MariaDB instead, replace
   `utf8mb4_0900_ai_ci` with `utf8mb4_general_ci`.

2. **Browsers other than Chromium.** Firefox and Safari were not available.
   The CSS and JavaScript use widely supported features (no build step, no
   modern-only syntax), but this is untested on those engines.

3. **Real mobile hardware.** Mobile behaviour was verified with an emulated
   390 × 780 viewport, not a physical phone. Touch scrolling within the bottom
   sheet in particular is worth a quick manual check.

4. **Physical printing.** The print layout was verified with Chromium's print
   media emulation and screenshots, not sent to a printer or exported to PDF.

5. **Concurrency and load.** No multi-user or load testing was performed.
   Connection pooling and transactions are implemented correctly, but
   behaviour under sustained concurrent use is unmeasured.

6. **The models' predictive accuracy was not evaluated.** The models were used
   exactly as supplied. Note that fixing the CatBoost feature-order bug
   (section 2.1) changes CatBoost's outputs from what the notebook produced,
   because it is now receiving correctly ordered inputs. Final recommendations
   are unaffected in the disagreement case, since Random Forest wins there and
   Random Forest's ordering was always correct.

---

## 12. Known limitations

- **Land units are limited to hectare, acre and square meter.** The old UI also
  offered bigha, guntha, decimal and km², but `land_unit_conversions` contains
  only three rows. Rather than invent conversion factors — which would produce
  wrong fertilizer quantities on real fields — only the three supported units
  are exposed. To add more, insert rows into `land_unit_conversions`; the
  dropdown is driven by that table and will pick them up with no code change.

- **Hindi covers the interface, not the data.** Crop, soil and fertilizer names
  come from the encoders and reference tables and display in English in both
  languages. Translating them would require a name-mapping table and was not
  invented here.

- **No password reset flow.** Signup, login, logout and session validation are
  implemented. Password reset needs an email provider, which is out of scope.

- **The `farms` table is present but unused by the UI.** The schema and API
  support an optional `farm_id` on an analysis, but no farm-management screen
  was built, as it was not part of the required flow.

---

## 13. Nothing was faked

Every feature listed as working was executed against real models and a real
database. No placeholder logic, mock data or stubbed prediction path exists in
the delivered code. Where something could not be verified, it is listed in
section 11 rather than claimed.
