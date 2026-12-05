# Automated Testing Documentation (NDI-CRP)

## 1. Backend & ML Test Suite (`pytest`)
Tests live under `backend/tests/` and are configured in `pyproject.toml`.

### Test Modules
1. **`backend/tests/test_ingestion.py`:** Verifies BIPAD API pagination exits cleanly when `results` is empty despite sentinel `count` and non-null `next`.
2. **`backend/tests/test_preprocessing.py`:** Verifies Nepal coordinate bounds, whitespace/null text normalization, external CSV/JSON ingestion, deduplication, and leakage-free chronological `historical_event_count`.
3. **`backend/tests/test_ml_pipeline.py`:** Verifies zero temporal leakage in `build_district_month_panel`, model loading (`v1.0.0`), missing feature imputation (`NaN` / `None`), reproducible outputs, and deterministic station threshold indicators.
4. **`backend/tests/test_database.py`:** Verifies full Alembic `upgrade` -> `downgrade` -> `upgrade` schema lifecycle, idempotent double-seeding across all 6 tables, and safe URL encoding of passwords containing special characters (`@`).
5. **`backend/tests/test_api.py`:** Verifies FastAPI `TestClient` across all endpoints (`GET /api/health`, `GET /api/incidents`, `GET /api/incidents/{id}`, `GET /api/statistics/*`, `GET /api/locations`, `POST /api/predictions`, `GET /api/models/info`, `GET /api/data/sources`), including `422` validation errors, `404` missing records, and prediction audit persistence.

### Execution Command
```powershell
cd C:\Users\dell\.gemini\antigravity\scratch\ndi-crp
.\.venv\Scripts\pytest.exe -v
```
