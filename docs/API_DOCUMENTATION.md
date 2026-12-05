# REST API Documentation (NDI-CRP)

Base URL (Local Development): `http://127.0.0.1:8000`
Interactive OpenAPI (Swagger UI): `http://127.0.0.1:8000/docs`

---

## 1. System Health
### `GET /api/health`
Verifies database connectivity and trained ML model readiness.
- **Response (`200 OK`):**
```json
{
  "status": "ok",
  "database": "connected",
  "model_loaded": true,
  "model_version": "v1.0.0",
  "timestamp_utc": "2026-12-05T08:00:00Z"
}
```
- Returns `503 Service Unavailable` if the database ping fails.

---

## 2. Historical Incidents
### `GET /api/incidents`
Paginated and filterable historical disaster records ordered newest-first.
- **Query Parameters:**
  - `page` (`int >= 1`, default `1`)
  - `page_size` (`1..500`, default `25`)
  - `disaster_type` (`Flood` | `Landslide` | `Heavy Rainfall`)
  - `district_id` (`int >= 1`)
  - `municipality_id` (`int >= 1`)
  - `severity_tier` (`Low` | `Moderate` | `High`)
  - `start_date`, `end_date` (`YYYY-MM-DD`; returns `422` if `start_date > end_date`)
  - `search` (`string`, matches incident title, district name, or external ID)
  - `has_coordinates` (`bool`)
- **Response (`200 OK`):** `{ "total", "page", "page_size", "total_pages", "items": [...] }`

### `GET /api/incidents/{incident_id}`
Returns detailed incident information including loss counts, source attribution, and monitoring stations in the incident's district.
- Returns `404 Not Found` if `incident_id` does not exist.

---

## 3. Statistics & Trends
### `GET /api/statistics/overview`
Returns aggregated KPIs directly from PostgreSQL (`total_incidents`, `flood_incidents`, `landslide_incidents`, `heavy_rainfall_incidents`, `district_coverage`, `total_districts`, `municipality_coverage`, `total_stations`, `rain_station_count`, `river_station_count`, `total_deaths`, `total_missing`, `total_injured`, `total_affected_families`, `total_houses_destroyed`, `date_min`, `date_max`, `recent_incidents`).

### `GET /api/statistics/districts`
Returns per-district disaster counts and loss totals across all 77 districts.
- **Optional Query Params:** `disaster_type`, `year` (`2000..2100`).

### `GET /api/statistics/trends`
Returns time-series hazard counts.
- **Query Params:** `granularity` (`yearly` | `monthly`), `district_id`, `start_year`, `end_year` (`422` if `start_year > end_year`).

---

## 4. Geographic Locations & Stations
### `GET /api/locations`
Returns standardized districts (`77`), municipalities (`774`), and hydro-met stations (`967`).
- **Query Params:** `district_id` (optional filter), `include_stations` (`bool`, default `true`).

---

## 5. Experimental Risk Classification
### `POST /api/predictions`
Runs the trained Random Forest historical activity tier classifier, computes local baseline-contrast feature explanations, evaluates optional deterministic hydro-met station thresholds, logs the request to `model_predictions`, and includes mandatory educational disclaimers.
- **Request Body:**
```json
{
  "district_id": 40,
  "month": 7,
  "rainfall_24h_mm": 85.0,
  "use_latest_station_if_omitted": true
}
```
- **Validation:** `month` must be `1..12` (`422` otherwise); `district_id` must exist in `districts` (`404` otherwise).

---

## 6. Model Metadata & Data Provenance
- **`GET /api/models/info`:** Returns active model name, version, temporal & spatial validation metrics, feature importances, and model/dataset limitations.
- **`GET /api/data/sources`:** Returns registered datasets, source URLs, retrieval dates, license notes, and record counts.

---

## 7. Live Official Alert Relay & Open-Source AI Assistant
### `GET /api/alerts/live`
Relays verified official alerts from `https://bipadportal.gov.np/api/v1/alert/` plus live DHM river/rain stations exceeding Warning or Danger levels (`district_id` and `severity` query filters supported). Falls back gracefully to locally cached DB snapshots when offline.

### `POST /api/assistant/chat`
Answers user questions grounded in live PostgreSQL statistics, Random Forest explanations, and live alerts. Connects to any OpenAI-compatible open-source LLM (`LLM_BASE_URL` e.g. local Ollama `http://127.0.0.1:11434/v1`) and falls back transparently to a grounded database analytical engine when the local LLM service is offline.
