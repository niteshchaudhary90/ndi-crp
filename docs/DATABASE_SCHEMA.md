# Database Schema & Entity Relationship Design (NDI-CRP)

## 1. Overview
The database is designed in **PostgreSQL** using **SQLAlchemy 2.0** ORM models and managed with **Alembic** migrations. It models Nepal's administrative hierarchy (`districts` -> `municipalities`), historical hazard records (`disaster_incidents`), environmental station readings (`environmental_measurements`), source provenance (`data_sources`), and experimental inference logs (`model_predictions`).

> Authentication tables (`users`, `audit_logs`) are intentionally omitted in the MVP to avoid unnecessary complexity for a public read-only analytical platform, consistent with security guidance.

---

## 2. Entity Relationship Diagram

```mermaid
erDiagram
    DATA_SOURCES ||--o{ DISASTER_INCIDENTS : provides
    DATA_SOURCES ||--o{ ENVIRONMENTAL_MEASUREMENTS : provides
    DISTRICTS ||--o{ MUNICIPALITIES : contains
    DISTRICTS ||--o{ DISASTER_INCIDENTS : locates
    MUNICIPALITIES ||--o{ DISASTER_INCIDENTS : locates
    DISTRICTS ||--o{ ENVIRONMENTAL_MEASUREMENTS : locates
    MUNICIPALITIES ||--o{ ENVIRONMENTAL_MEASUREMENTS : locates
    DISTRICTS ||--o{ MODEL_PREDICTIONS : evaluates
    MUNICIPALITIES ||--o{ MODEL_PREDICTIONS : evaluates

    DATA_SOURCES {
        int id PK
        string source_code UK
        string name
        string organization
        string base_url
        text license_info
        text coverage_notes
        datetime last_retrieved_at
        int record_count
    }

    DISTRICTS {
        int id PK
        int bipad_id UK
        string code UK
        string name_en
        string name_ne
        int province_id
        string province_name
        float centroid_lat
        float centroid_lon
        text bbox_json
    }

    MUNICIPALITIES {
        int id PK
        int bipad_id UK
        int district_id FK
        string code UK
        string name_en
        string name_ne
        string municipality_type
        float centroid_lat
        float centroid_lon
    }

    DISASTER_INCIDENTS {
        int id PK
        string external_disaster_id UK
        int source_id FK
        int district_id FK
        int municipality_id FK
        int hazard_id
        string disaster_type
        string title
        date event_date
        datetime incident_timestamp
        datetime reported_at
        float latitude
        float longitude
        bool verified
        text cause
        int deaths
        int missing
        int injured
        int affected_families
        int houses_destroyed
        bigint estimated_loss_npr
        int historical_event_count
        string nearest_rain_station_id
        float nearest_rain_station_km
        string severity_tier
    }

    ENVIRONMENTAL_MEASUREMENTS {
        int id PK
        string measurement_uid UK
        int source_id FK
        int district_id FK
        int municipality_id FK
        string station_external_id
        string station_name
        string measurement_type
        string basin
        float latitude
        float longitude
        float elevation_m
        datetime measured_at
        float rainfall_24h_mm
        float rainfall_1h_mm
        float river_water_level_m
        float river_warning_level_m
        float river_danger_level_m
        float temperature_min_c
        float temperature_max_c
        float humidity_pct
        string station_status
    }

    MODEL_PREDICTIONS {
        int id PK
        int district_id FK
        int municipality_id FK
        string model_name
        string model_version
        text input_payload_json
        string predicted_class
        text class_probabilities_json
        text top_factors_json
        text disclaimer
        datetime created_at
    }
```

---

## 3. Indexing Strategy
- **`disaster_incidents`:**
  - Unique index on `external_disaster_id` (enables idempotent ingestion/upsert).
  - B-tree indexes on `disaster_type`, `event_date`, `district_id`, `municipality_id`, `(disaster_type, event_date)`, and `(district_id, event_date)` for fast dashboard filters and trend queries.
- **`environmental_measurements`:**
  - Unique index on `measurement_uid` (`{measurement_type}:{station_external_id}:{measured_at}`) to prevent duplicate sensor snapshots even when `measured_at` is null.
  - Composite index on `(measurement_type, measured_at)` plus indexes on `district_id`, `station_external_id`, and `measured_at`.
- **`districts` & `municipalities`:**
  - Unique indexes on `bipad_id` and `code`; standard index on `name_en` and `district_id`.
- **`model_predictions`:**
  - Indexes on `district_id` and `created_at` for auditability and history.

---

## 4. Migrations & Idempotent Seeding
- **ORM Models:** `backend/app/db/models.py`
- **Migration Script:** `backend/alembic/versions/0001_initial_schema.py`
- **Seeding Script:** `backend/app/db/seed.py` (loads `77` districts, `774` municipalities, `12,907` incidents, `967` station/weather records, and `4` data sources idempotently in 1,000-row batches).
