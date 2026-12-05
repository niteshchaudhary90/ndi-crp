# Project Overview: Nepal Disaster Intelligence & Community Risk Platform (NDI-CRP)

## 1. Problem Statement
Nepal experiences recurring hydrometeorological and geological disasters—most notably **floods** in the Terai and river basins, and **landslides** in the hills and mountain regions—especially during the monsoon season. Although public portals such as Nepal's official **BIPAD Portal** (Building Information Platform Against Disaster) publish rich historical incident and station data, students, researchers, and local communities often lack a unified analytical platform to:

1. Explore cleaned, standardized historical flood and landslide trends across Nepal's 77 districts and local municipalities.
2. Inspect geographic clusters and station measurements alongside historical disaster records.
3. Understand how environmental and historical indicators relate to incident characteristics using explainable machine learning models.

## 2. Project Objectives
- **Data Engineering:** Build a reproducible ingestion and preprocessing pipeline using genuine public APIs (BIPAD Portal API v1) with schema validation, deduplication, and standardized administrative mapping.
- **Exploratory Data Analysis & ML:** Perform disciplined exploratory analysis, avoid spatial/temporal leakage, and train explainable Decision Tree and Random Forest models only where defensible target labels exist (or fall back to transparent historical/rule-based indicators if labels are insufficient).
- **Database & API:** Store normalized administrative, incident, environmental, source provenance, and prediction audit data in PostgreSQL, served via a validated FastAPI REST API.
- **Interactive Web Application:** Deliver a responsive React + TypeScript + Tailwind CSS dashboard featuring an interactive Leaflet map of Nepal, trend visualizations, experimental risk analysis with clear disclaimers, and data provenance transparency.
- **Reliability & DevOps:** Enforce automated testing, Git version control, local/database backup & recovery procedures, and Docker containerization.

## 3. Scope & Educational Disclaimer
**IMPORTANT:** NDI-CRP is an **educational and analytical decision-support prototype**.
- It does **not** issue official emergency alerts or early warnings.
- It does **not** replace Nepal's official authorities (NDRRMA / BIPAD Portal / DHM).
- Any machine learning classification score produced by the platform is an **experimental analytical output** based on historical records, **not** a certified or guaranteed probability of a future disaster.
