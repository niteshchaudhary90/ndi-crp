# NDI-CRP Implementation Checklist

> Note: Items are only checked `[x]` after actual execution and verification.

## Milestone 1: Project Foundation & Environment Verification
- [x] Create monorepo directory structure (`data/`, `ml/`, `backend/`, `frontend/`, `reports/`, `docs/`, `scripts/`)
- [x] Create `.gitignore` and `.env.example` (no secrets committed)
- [x] Verify external data source reachability (`bipadportal.gov.np/api/v1/`, `dhm.gov.np`, `icimod.org`)
- [x] Create Python `.venv` and install verified backend/ML dependencies
- [x] Initialize Git repository and create initial baseline commit (`Initial project setup`)
- [x] Create and verify local ZIP backup script (`scripts/backup_project.ps1`)
- [x] Install missing local runtime tools on workstation (Node.js v26.14.0, PostgreSQL 16.16, Docker 29.10.1)

## Milestone 2: Data Ingestion, Validation & Dictionary
- [x] Implement BIPAD API v1 ingestion (`ml/ingest_bipad.py`) for hazards, districts, municipalities, incidents, rain/river stations
- [x] Implement CSV/JSON cleaning, standardization, deduplication, and validation (`ml/preprocess.py`)
- [x] Save raw snapshots (`data/raw/`) and processed datasets (`data/processed/`)
- [x] Generate Data Validation Report (`data/reports/`)
- [x] Complete `docs/DATA_DICTIONARY.md` and `docs/DATA_SOURCES.md`
- [x] Verify automated ingestion & preprocessing unit tests (`pytest`: 5/5 passed)

## Milestone 3: Exploratory Data Analysis & Explainable ML Pipeline
- [x] Implement EDA script (`ml/eda.py`) and save 5 figures to `reports/figures/`
- [x] Evaluate defensibility of supervised labels and enforce strict temporal & spatial anti-leakage design
- [x] Implement `ml/train.py` (Dummy vs Decision Tree vs Random Forest comparison) and `ml/explain.py`
- [x] Save versioned model artifacts & evaluation report (`ml/artifacts/model_v1.0.0.joblib`, plots `06` & `07`)
- [x] Complete `docs/ML_METHODOLOGY.md` and `docs/LIMITATIONS.md`
- [x] Verify automated ML & anti-leakage unit tests (`pytest`: 8/8 passed)

## Milestone 4: PostgreSQL Database Schema, Migrations & Seeding
- [x] Design normalized SQLAlchemy ORM models (`data_sources`, `districts`, `municipalities`, `disaster_incidents`, `environmental_measurements`, `model_predictions`)
- [x] Initialize Alembic and create initial migration (`0001_initial_schema.py`)
- [x] Implement and verify idempotent database seed script (`backend/app/db/seed.py`)
- [x] Complete `docs/DATABASE_SCHEMA.md`
- [x] Run `alembic upgrade head` and `python -m app.db.seed` against live PostgreSQL (`77` districts, `774` municipalities, `12,907` incidents, `967` stations, `4` data sources)

## Milestone 5: FastAPI Backend & Automated Backend/ML Tests
- [x] Implement Pydantic schemas, service layer, and all required `/api/*` endpoints
- [x] Configure CORS, structured logging, environment validation, and error handling
- [x] Write and execute Pytest suite (API + DB + ML + ingestion + preprocessing tests)
- [x] Verify live FastAPI endpoints against seeded PostgreSQL 16 (`ndicrp_db`)
- [x] Complete `docs/API_DOCUMENTATION.md` and `docs/TESTING.md`

## Milestone 6: React + TypeScript Frontend & Interactive Nepal Map
- [x] Scaffold Vite + React + TypeScript + Tailwind CSS frontend (`frontend/`)
- [x] Build reusable layout, loading/empty/error states, charts, and Leaflet Nepal map
- [x] Implement all 7 pages connected to live FastAPI endpoints (`Overview`, `Map`, `Risk Analysis`, `Historical`, `Analytics`, `Data Sources`, `About`)
- [x] Write and run frontend component tests (`vitest`: 4/4 passed; `tsc -b && vite build`: succeeded)

## Milestone 7: Backup & Recovery, Docker Deployment & Final QA
- [x] Implement and verify local project ZIP backup & extraction restore test (`scripts/backup_project.ps1`)
- [x] Implement and verify PostgreSQL `pg_dump` / `pg_restore` backup & SQL restore verification (`scripts/backup_db.ps1`, `scripts/restore_db.ps1`)
- [x] Create Dockerfiles, `.dockerignore`, `nginx.conf`, and validated `docker-compose.yml` (`docker compose config` exit 0)
- [x] Complete `docs/BACKUP_AND_RECOVERY.md`, `docs/DEPLOYMENT.md`, and final `README.md` with verified screenshots
- [x] Execute full live browser QA across all 7 pages, final `pytest` + `vitest` + `vite build`, and prepare internship portfolio notes

## Milestone 8: Live Official Alert Relay & Open-Source AI Assistant
- [x] Implement `GET /api/alerts/live` relaying real NDRRMA BIPAD `/api/v1/alert/` & DHM Danger/Warning river/rain stations
- [x] Implement `POST /api/assistant/chat` supporting OpenAI-compatible open-source LLMs (Ollama / Llama 3.2) + PostgreSQL grounded fallback
- [x] Build frontend `Live Alerts` page (`/alerts` with browser notification opt-in) and floating `AiAssistantDrawer`
- [x] Verify automated backend (`17/17` Pytest) and frontend (`5/5` Vitest + `vite build`) test suites
