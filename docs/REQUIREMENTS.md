# System Requirements Specification (NDI-CRP)

## 1. Functional Requirements

### 1.1 Data Ingestion & Processing
- Fetch real historical disaster incidents, hazards, districts, municipalities, wards, rainfall stations, and river stations from verified public endpoints (`https://bipadportal.gov.np/api/v1/`).
- Support importing local CSV and JSON files.
- Persist unmodified raw snapshots in `data/raw/` and cleaned, standardized datasets in `data/processed/`.
- Standardize district names, municipality names, ISO-8601 dates, and geographic coordinates (`latitude`, `longitude`).
- Generate a machine-readable and human-readable Data Validation Report in `data/reports/`.

### 1.2 Machine Learning & Analytics
- Perform EDA covering missing values, duplicates, hazard distribution, district frequency, temporal trends, and spatial distribution; save charts to `reports/figures/`.
- Enforce reproducible preprocessing with fixed random seeds and zero data leakage.
- Compare Decision Tree Classifier and Random Forest Classifier using spatial/temporal validation splits where defensible labels exist.
- Expose feature importance, prediction factor explanations, and explicit model/dataset limitations.

### 1.3 Backend REST API (FastAPI)
- `GET /api/health` — service and database health status.
- `GET /api/incidents` — paginated, filterable disaster incidents (district, hazard type, date range, search).
- `GET /api/incidents/{incident_id}` — single incident details including environmental/loss context.
- `GET /api/statistics/overview` — real aggregated KPI metrics from the database.
- `GET /api/statistics/districts` — district-level historical aggregations.
- `GET /api/statistics/trends` — time-series aggregations (yearly/monthly by hazard type).
- `GET /api/locations` — standardized districts and municipalities list with centroids.
- `POST /api/predictions` — experimental risk classification with input validation, factor explanations, and limitation disclaimer.
- `GET /api/models/info` — trained model version, validation metrics, feature importances, and disclaimers.
- `GET /api/data/sources` — registered dataset provenance, URLs, retrieval dates, and coverage notes.

### 1.4 Database (PostgreSQL + Alembic)
- Normalized schema with `districts`, `municipalities`, `disaster_incidents`, `environmental_measurements`, `model_predictions`, and `data_sources`.
- Primary keys, foreign keys, indexes on frequent filters, Alembic migrations, and idempotent seeding.

### 1.5 Frontend (React + TypeScript + Vite + Tailwind CSS)
- Seven dedicated pages: Overview Dashboard, Interactive Nepal Map, Risk Analysis, Historical Analysis, Analytics, Data Sources, and About.
- All dashboard KPIs, charts, and map markers must be fetched from the FastAPI backend (zero hardcoded metrics).
- Proper loading, empty, and error states.

## 2. Non-Functional Requirements
- **Security:** Environment-based secrets via `.env` (never committed), Pydantic validation, parameterized SQLAlchemy queries, sanitized error responses, explicit CORS origins.
- **Testing:** Automated test coverage for backend API endpoints, ML pipeline reproducibility, and frontend components.
- **Backup & Recovery:** Git version control, local ZIP snapshots outside the working tree, `pg_dump` / `pg_restore` PostgreSQL backups, and ML/data artifact archiving.
- **Deployment:** Dockerfiles for backend and frontend plus `docker-compose.yml` for local multi-container orchestration.
