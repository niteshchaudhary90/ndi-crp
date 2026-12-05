# System Architecture (NDI-CRP)

## 1. High-Level Architecture
NDI-CRP follows a clean, decoupled multi-layer architecture separating data ingestion/ML training from live API serving, persistent storage, and interactive visualization:

```text
+-------------------------------------------------------------------+
|                     External Open Data Sources                    |
|   BIPAD Portal API v1 (NDRRMA)  |  DHM Station Feeds (via BIPAD)  |
+---------------------------------+---------------------------------+
                                  |
                                  v
+-------------------------------------------------------------------+
|                  Data & ML Pipeline (Python / ml/)                |
|  ingest_bipad.py -> data/raw/ -> preprocess.py -> data/processed/ |
|  eda.py -> reports/figures/  |  train.py -> ml/artifacts/*.joblib |
+---------------------------------+---------------------------------+
                                  |
             +--------------------+--------------------+
             |                                         |
             v                                         v
+-------------------------+               +-------------------------+
|   PostgreSQL Database   |               |   Trained ML Artifacts  |
| - districts             |               | - model.joblib          |
| - municipalities        |               | - preprocessor.joblib   |
| - disaster_incidents    |               | - metadata.json         |
| - environmental_meas... |               +------------+------------+
| - model_predictions     |                            |
| - data_sources          |                            |
+------------+------------+                            |
             |                                         |
             +--------------------+--------------------+
                                  |
                                  v
+-------------------------------------------------------------------+
|                 FastAPI Backend (backend/app/)                    |
|  SQLAlchemy ORM  |  Pydantic Schemas  |  CORS & Error Middleware  |
|  REST Endpoints (/api/health, /incidents, /statistics, /predict)  |
+---------------------------------+---------------------------------+
                                  | HTTP / JSON
                                  v
+-------------------------------------------------------------------+
|         React + TypeScript + Tailwind Frontend (frontend/)        |
|  Overview  |  Nepal Leaflet Map  |  Risk Analysis  |  Historical  |
|  Analytics |  Data Sources       |  About                         |
+-------------------------------------------------------------------+
```

## 2. Technology Choices & Rationale
- **Python 3.12 + Pandas / NumPy / Scikit-learn:** Industry-standard ecosystem for tabular ETL, reproducible preprocessing, Decision Tree / Random Forest training, and FastAPI integration.
- **FastAPI + Pydantic v2:** Fast async-capable Python API framework with automatic OpenAPI (`/docs`) schema generation and strict request/response validation.
- **PostgreSQL + SQLAlchemy 2.0 + Alembic:** Relational integrity for Nepal's district-municipality-incident hierarchy, reliable indexing for date/hazard queries, and versioned schema migrations.
- **React + TypeScript + Vite + Tailwind CSS:** Modern, type-safe SaaS frontend architecture with fast build times and responsive styling.
- **Leaflet (`react-leaflet`) + Recharts:** Lightweight OpenStreetMap tile rendering for Nepal geospatial points and clean interactive charts.
- **Docker + Docker Compose:** Reproducible environment packaging for backend, frontend, and PostgreSQL.
