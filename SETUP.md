# Setup Guide

Follow these steps in order. The whole process usually takes about ten minutes.

---

## 1. Requirements

| Software | Version           | Check with          |
|----------|-------------------|---------------------|
| Python   | 3.10 or newer     | `python --version`  |
| MySQL    | 8.0 or newer      | `mysql --version`   |
| pip      | any recent        | `pip --version`     |

A modern browser (Chrome, Edge, Firefox or Safari) is needed to use the app.

---

## 2. Extract the project

```bash
unzip AI_Soil_Nutrient_System_Final.zip
cd AI_Soil_Nutrient_System
```

---

## 3. Create the database

The schema file creates the database, all tables and all reference data.

```bash
mysql -u root -p < database/schema.sql
```

Verify it worked:

```bash
mysql -u root -p -e "USE soil_nutrient_system; SHOW TABLES;"
```

You should see twelve tables. Check the reference data loaded:

```bash
mysql -u root -p -e "USE soil_nutrient_system; \
  SELECT COUNT(*) AS crops FROM crop_npk_requirements; \
  SELECT COUNT(*) AS doses FROM crop_fertilizer_doses;"
```

Expect 27 crops and 81 dose rows.

### Optional: use a dedicated database user

Running the app as `root` is fine for a college demo, but a scoped user is
better practice:

```sql
CREATE USER 'soil_app'@'localhost' IDENTIFIED BY 'choose_a_strong_password';
GRANT ALL PRIVILEGES ON soil_nutrient_system.* TO 'soil_app'@'localhost';
FLUSH PRIVILEGES;
```

---

## 4. Configure the environment

```bash
cp .env.example .env
```

Open `.env` and set at least these two values:

```ini
DB_PASSWORD=your_actual_mysql_password
JWT_SECRET=paste_a_long_random_string_here
```

Generate a strong secret:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

**The application will refuse to sign anyone in while `JWT_SECRET` is empty.**
This is deliberate: an empty signing key would make every session forgeable.

---

## 5. Install Python dependencies

```bash
pip install -r requirements.txt
```

A virtual environment is recommended:

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate

pip install -r requirements.txt
```

> **Important:** `requirements.txt` pins `scikit-learn==1.6.1`. The supplied
> models and encoders were pickled with that version. Installing a different
> minor version produces `InconsistentVersionWarning` and unpickling is not
> guaranteed to be correct. Do not "upgrade" this pin.

---

## 6. Start the server

```bash
uvicorn backend.main:app --reload --port 8000
```

Run this from the project root (the folder containing `backend/`), not from
inside `backend/`.

Expected startup output:

```
INFO  Loading trained models and encoders...
INFO  Engine ready | crops=27 soils=12 reference=mysql
INFO  ML engine loaded successfully.
INFO  Serving frontend from .../frontend
INFO  Uvicorn running on http://127.0.0.1:8000
```

---

## 7. Open the application

Visit **http://127.0.0.1:8000**

Check that everything is healthy first:

**http://127.0.0.1:8000/api/health**

```json
{
  "status": "ok",
  "engine": { "loaded": true, "crops": 27, "soil_types": 12,
              "reference_source": "mysql" },
  "database": "connected"
}
```

If `status` is `"ok"`, the models loaded and MySQL is reachable.

---

## 8. Try it end to end

1. Click **Create Account** and register.
2. On the analysis page choose a crop (for example Rice) and a soil type
   (for example Loamy).
3. Enter values, for example:

   | Field         | Value |
   |---------------|-------|
   | Nitrogen      | 50    |
   | Phosphorus    | 20    |
   | Potassium     | 25    |
   | Temperature   | 26    |
   | Humidity      | 60    |
   | Soil Moisture | 40    |
   | Land Size     | 1     |
   | Land Unit     | Acre  |

4. Click **Analyze**. All three nutrients should come back `LOW` with
   fertilizer recommendations, dosage ranges and organic alternatives.
5. Click **Print Report** to check the print layout.
6. Open **History** to see the saved analysis, view it, then delete it.

To see the `HIGH` path, run the same crop with N 300, P 200, K 200. Each
nutrient should report `HIGH` with "No additional fertilizer required."

---

## Serving the frontend separately (optional)

By default FastAPI serves the frontend, so everything runs on one origin and
no CORS configuration is needed. To host the frontend elsewhere (Live Server,
Nginx, Apache):

1. In `.env` set:
   ```ini
   SERVE_FRONTEND=false
   CORS_ORIGINS=http://127.0.0.1:5500
   ```
2. In `frontend/js/config.js` set:
   ```js
   API_BASE_URL: 'http://127.0.0.1:8000'
   ```
3. Serve the `frontend/` folder with your web server.

---

## Deploying to a server

1. Set `DEBUG=false` and a real `CORS_ORIGINS` (not `*`).
2. Use a fresh `JWT_SECRET`, different from any development value.
3. Run behind a process manager and a reverse proxy:
   ```bash
   uvicorn backend.main:app --host 0.0.0.0 --port 8000 --workers 4
   ```
4. Terminate HTTPS at the proxy (Nginx, Caddy or your host's load balancer).
5. Restrict the MySQL user to only `soil_nutrient_system`.
6. Back up the database regularly, especially `ml_retraining_dataset`.

---

## Troubleshooting

**`Access denied for user ...`**
The credentials in `.env` do not match MySQL. Confirm with
`mysql -u <user> -p`.

**`Can't connect to MySQL server`**
MySQL is not running. Start it (`sudo service mysql start`, or via XAMPP /
MySQL Workbench on Windows).

**`status: "degraded"` and `database: "unavailable"`**
The models loaded but MySQL is unreachable. Check `DB_HOST`, `DB_PORT` and
that the database exists.

**Login always fails with a 500 error**
`JWT_SECRET` is empty in `.env`. Set it and restart.

**`InconsistentVersionWarning` on startup**
Your scikit-learn version differs from 1.6.1:
```bash
pip install scikit-learn==1.6.1
```

**Crop or soil dropdown is empty**
The engine did not load. Open `/api/health`; if `engine.loaded` is `false`,
confirm the five `.joblib` files are present in `backend/models/`.

**`ModuleNotFoundError: No module named 'backend'`**
You are running uvicorn from the wrong directory. `cd` to the project root
(the folder containing `backend/`).

**Frontend loads but every request fails**
You set `SERVE_FRONTEND=false` without setting `API_BASE_URL` in
`frontend/js/config.js`, or the origin is missing from `CORS_ORIGINS`.

---

## Exporting the retraining dataset

```bash
mysql -u root -p --batch --raw \
  -e "SELECT * FROM soil_nutrient_system.ml_retraining_dataset" \
  | sed 's/\t/,/g' > ml_retraining_dataset.csv
```

For actual retraining, export only verified rows:

```sql
SELECT nitrogen, phosphorus, potassium, temperature, humidity,
       soil_moisture, soil_type, crop_type,
       COALESCE(verified_label, final_prediction) AS label
FROM ml_retraining_dataset
WHERE is_verified = 1;
```

More options are documented at the end of `database/schema.sql`.
