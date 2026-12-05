# Nepal Disaster Intelligence & Community Risk Platform (NDI-CRP)

> **Educational & Analytical Disclaimer:** NDI-CRP is an educational and analytical decision-support prototype built for software engineering, data engineering, and machine learning research. It does **not** issue official emergency alerts, guaranteed future disaster predictions, or government-certified risk assessments. For authoritative alerts in Nepal, always consult [NDRRMA / BIPAD Portal](https://bipadportal.gov.np/) and the [Department of Hydrology and Meteorology (DHM)](https://www.dhm.gov.np/).

---

## Problem Statement & Objectives
Nepal faces frequent floods, landslides, and extreme rainfall events—with **`88.68%` (`11,446 / 12,907`)** of historical incidents occurring during the June–September monsoon season. Although public portals publish incident logs and station feeds, students, planners, and researchers often lack a unified, cleaned, explainable analytical platform.

**Objectives:**
1. Ingest, standardize, deduplicate, and validate genuine disaster data from Nepal's **BIPAD Portal API v1**.
2. Conduct rigorous Exploratory Data Analysis (EDA) and train explainable machine learning models (**Decision Tree** vs **Random Forest**) using strict temporal & spatial anti-leakage validation.
3. Persist normalized administrative, incident, environmental station, provenance, and prediction logs in **PostgreSQL 16** via **SQLAlchemy 2.0** and **Alembic**.
4. Serve validated REST APIs using **FastAPI** and visualize patterns on a responsive **React + TypeScript + Tailwind + Leaflet** web application.
5. Maintain production-grade engineering hygiene: automated tests, `.env` secret isolation, Git history, verified local/DB backups, and Docker containerization.

---

## Key Features
- **Automated BIPAD API v1 ETL (`ml/ingest_bipad.py`, `ml/preprocess.py`):** Ingested `13,420` raw Flood, Landslide, and Heavy Rainfall records (`2011-05-10` to `2026-12-03`), removed `513` legacy `drr_api` content duplicates, mapped all `77 / 77` districts and `774` municipalities/local levels, and paired `967` DHM/BIPAD monitoring stations.
- **Explainable ML Pipeline (`ml/train.py`, `ml/explain.py`):** Leakage-free district-month historical activity tier classifier (`Low = 0`, `Moderate = 1–2`, `Elevated = 3+`) with local baseline-contrast factor explanations and separate deterministic DHM hydro-met station threshold indicators.
- **FastAPI REST Backend (`backend/app/`):** 12+ validated endpoints (`/api/health`, `/api/incidents`, `/api/statistics/*`, `/api/locations`, `/api/predictions`, `/api/models/info`, `/api/data/sources`, `/api/alerts/live`, `/api/assistant/chat`) with Swagger docs at `/docs`.
- **8-Page React SaaS UI + AI Assistant (`frontend/`):** Overview Dashboard, Live Official Alerts Relay (`/alerts` with browser notifications), Interactive Nepal Leaflet Map, Risk Analysis, Historical Explorer, ML Analytics, Data Sources, About, plus a floating ChatGPT-style Open-Source AI Assistant (`Ollama / OpenAI-Compatible` + grounded PostgreSQL fallback).
- **Mandatory Backup & Recovery (`scripts/`):** External ZIP snapshot utility (`backup_project.ps1`) and PostgreSQL custom-format dump/restore scripts (`backup_db.ps1`, `restore_db.ps1`).

---

## Screenshots

### Overview Dashboard
![NDI-CRP Overview Dashboard](docs/screenshots/overview_dashboard.png)

### Interactive Nepal Map
![NDI-CRP Interactive Nepal Map](docs/screenshots/nepal_map.png)

---

## System Architecture
```text
BIPAD API v1 (NDRRMA / DHM telemetry)
        │
        ▼
Python ETL & ML Pipeline (ml/) ──► data/raw/ & data/processed/ & ml/artifacts/
        │
        ▼
PostgreSQL 16 (Alembic + 6 Normalized Tables)
        │
        ▼
FastAPI REST Backend (backend/app/) ──► OpenAPI (/docs) & JSON Endpoints
        │
        ▼
React 18 + TypeScript + Tailwind + Recharts + Leaflet SPA (frontend/)
```
See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and [docs/DATABASE_SCHEMA.md](docs/DATABASE_SCHEMA.md) for diagrams and schema details.

---

## Technology Stack
- **Data Science & ML:** Python 3.12, Pandas, NumPy, Scikit-learn, Joblib, Matplotlib, Seaborn
- **Backend:** FastAPI, Pydantic v2, Uvicorn, SQLAlchemy 2.0, Alembic, Psycopg2
- **Database:** PostgreSQL 16
- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, Recharts, React Leaflet (OpenStreetMap), Lucide Icons
- **Testing & DevOps:** Pytest, FastAPI TestClient, Vitest, React Testing Library, Docker, Docker Compose, Git

---

## Installation & Execution Commands

### 1. Environment Setup
```powershell
git clone <YOUR_GITHUB_REPO_URL> ndi-crp
cd ndi-crp
Copy-Item .env.example .env
# Edit .env and set POSTGRES_PASSWORD and DATABASE_URL
```

### 2. Python Virtual Environment, Data & ML Pipeline
```powershell
python -m venv .venv
.\.venv\Scripts\pip.exe install -r ml\requirements.txt

# Optional: refresh raw BIPAD data, preprocess, EDA, and train ML model
.\.venv\Scripts\python.exe -m ml.ingest_bipad
.\.venv\Scripts\python.exe -m ml.preprocess
.\.venv\Scripts\python.exe -m ml.eda
.\.venv\Scripts\python.exe -m ml.train
```

### 3. PostgreSQL Migration & Seeding
```powershell
cd backend
..\.venv\Scripts\alembic.exe upgrade head
..\.venv\Scripts\python.exe -m app.db.seed
```

### 4. Run Backend & Frontend Locally
**Terminal 1 (FastAPI Backend):**
```powershell
cd backend
..\.venv\Scripts\uvicorn.exe app.main:app --reload --host 127.0.0.1 --port 8000
```
**Terminal 2 (React Frontend):**
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` (UI) and `http://127.0.0.1:8000/docs` (Swagger API).

### 5. Docker Compose (Full Stack)
```powershell
docker compose up --build -d
```

### 6. Automated Tests
```powershell
# Backend, DB, Ingestion, Preprocessing, and ML tests (14 passed)
.\.venv\Scripts\pytest.exe -v

# Frontend component tests & production TypeScript build (4 passed)
cd frontend
npm test
npm run build
```

---

## Verified Dataset Sources & ML Evaluation Results
- **Primary Source:** [BIPAD Portal API v1](https://bipadportal.gov.np/api/v1/) (NDRRMA, Government of Nepal) & syndicated [DHM](https://www.dhm.gov.np/) rainfall/river station feeds (`12,907` cleaned incidents, `967` monitoring stations).
- **ML Validation (`v1.0.0`, `9,240` district-month panel rows `2017–2026`):**
  - **Temporal Holdout (`2024–2026`, `n = 2,772`):**
    - `DummyClassifier` (`most_frequent`): Accuracy `58.08%`, Macro-F1 `0.2449`
    - `DecisionTreeClassifier`: Accuracy `69.37%`, Macro-F1 `0.5971`
    - **`RandomForestClassifier` (Selected):** Accuracy **`71.46%`**, Macro-F1 **`0.6126`** (`Low F1=0.8440`, `Moderate F1=0.3090`, `Elevated F1=0.6847`)
  - **Spatial 5-Fold `GroupKFold` (Unseen Districts):**
    - `RandomForestClassifier`: Accuracy **`70.56% ± 1.62%`**, Macro-F1 **`0.5824 ± 0.0183`**

---

## Limitations & Future Improvements
- **Limitations:** BIPAD logs are presence-only event records without aligned 2011–2026 daily gridded rainfall/soil moisture time series; `Moderate (1–2)` activity tier has lower F1 (`0.3090`) than `Low`/`Elevated`; model outputs are educational historical patterns, never official forecasts. See [docs/LIMITATIONS.md](docs/LIMITATIONS.md).
- **Future Work:** Integrate historical CHIRPS/DHM daily gridded rainfall, DEM slope/aspect terrain susceptibility rasters, automated daily BIPAD incremental sync jobs, and cloud CI/CD pipelines.

---

## Documentation Index
- [Project Overview](docs/PROJECT_OVERVIEW.md)
- [Requirements](docs/REQUIREMENTS.md)
- [System Architecture](docs/ARCHITECTURE.md)
- [Data Sources](docs/DATA_SOURCES.md)
- [Data Dictionary](docs/DATA_DICTIONARY.md)
- [ML Methodology](docs/ML_METHODOLOGY.md)
- [Database Schema](docs/DATABASE_SCHEMA.md)
- [API Documentation](docs/API_DOCUMENTATION.md)
- [Testing Guide](docs/TESTING.md)
- [Backup & Recovery](docs/BACKUP_AND_RECOVERY.md)
- [Deployment Guide](docs/DEPLOYMENT.md)
- [Limitations](docs/LIMITATIONS.md)
- [Implementation Checklist](docs/IMPLEMENTATION_CHECKLIST.md)
