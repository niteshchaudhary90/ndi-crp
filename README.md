# Nepal Disaster Intelligence & Community Risk Platform (NDI-CRP)

> **Educational & Analytical Disclaimer:** NDI-CRP is an educational and analytical decision-support prototype built for software engineering, data engineering, and machine learning study. It does **not** provide official emergency alerts, guaranteed future disaster predictions, or government-certified risk assessments. For official disaster alerts in Nepal, refer to [NDRRMA / BIPAD Portal](https://bipadportal.gov.np/) and the [Department of Hydrology and Meteorology (DHM)](https://www.dhm.gov.np/).

## Overview
**NDI-CRP** is a full-stack disaster analytics platform focused on Nepal's historical disasters (especially floods and landslides), district and municipal patterns, hydrometeorological station records, interactive geospatial mapping, and explainable experimental risk classification.

## Current Project Status
- **Milestone 1 (In Progress):** Project structure, configuration templates, architecture docs, Python virtual environment, and Git repository initialization.
- Detailed progress is tracked in [docs/IMPLEMENTATION_CHECKLIST.md](docs/IMPLEMENTATION_CHECKLIST.md).

## Tech Stack
- **Data Science & ML:** Python 3.12, Pandas, NumPy, Scikit-learn (Decision Tree & Random Forest), Matplotlib, Seaborn
- **Backend:** FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic
- **Database:** PostgreSQL
- **Frontend:** React, TypeScript, Vite, Tailwind CSS, Recharts, React Leaflet (OpenStreetMap)
- **Testing & DevOps:** Pytest, FastAPI TestClient, Vitest, Docker, Docker Compose, Git/GitHub

## Project Structure
```text
ndi-crp/
├── backend/       # FastAPI application, SQLAlchemy models, Alembic migrations, tests
├── data/          # Raw snapshots, processed datasets, validation reports
├── docs/          # Architecture, data dictionary, ML methodology, backup & deployment guides
├── frontend/      # React + TypeScript + Tailwind + Leaflet web application
├── ml/            # BIPAD API ingestion, preprocessing, EDA, training, explainability
├── reports/       # Generated EDA and model evaluation figures
└── scripts/       # Backup, database dump/restore, and maintenance scripts
```

## Documentation Index
- [Project Overview](docs/PROJECT_OVERVIEW.md)
- [Requirements](docs/REQUIREMENTS.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Implementation Checklist](docs/IMPLEMENTATION_CHECKLIST.md)
- Additional technical docs (`DATA_DICTIONARY.md`, `DATA_SOURCES.md`, `ML_METHODOLOGY.md`, `DATABASE_SCHEMA.md`, `API_DOCUMENTATION.md`, `BACKUP_AND_RECOVERY.md`, `TESTING.md`, `DEPLOYMENT.md`, `LIMITATIONS.md`) will be populated as each milestone is implemented and verified.
