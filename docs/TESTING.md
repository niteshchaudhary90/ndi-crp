# Automated Testing Documentation (NDI-CRP)

## 1. Backend & ML Test Suite (`pytest`)
Tests live under `backend/tests/` and are configured in `pyproject.toml`.

### Test Modules
1. **`backend/tests/test_ingestion.py`:** Verifies BIPAD API pagination exits cleanly when `results` is empty despite sentinel `count` and non-null `next`.
2. **`backend/tests/test_preprocessing.py`:** Verifies Nepal coordinate bounds, whitespace/null text normalization, external CSV/JSON ingestion, deduplication, and leakage-free chronological `historical_event_count`.
3. **`backend/tests/test_ml_pipeline.py`:** Verifies zero temporal leakage in `build_district_month_panel`, model loading (`v1.0.0`), missing feature imputation (`NaN` / `None`), reproducible outputs, and deterministic station threshold indicators.
4. **`backend/tests/test_database.py`:** Verifies full Alembic `upgrade` -> `downgrade` -> `upgrade` schema lifecycle, idempotent double-seeding across all 6 tables, and safe URL encoding of passwords containing special characters (`@`).
5. **`backend/tests/test_api.py`:** Verifies FastAPI `TestClient` across all endpoints (`GET /api/health`, `GET /api/incidents`, `GET /api/incidents/{id}`, `GET /api/statistics/*`, `GET /api/locations`, `POST /api/predictions`, `GET /api/models/info`, `GET /api/data/sources`), including `422` validation errors, `404` missing records, and prediction audit persistence.
6. **`backend/tests/test_alerts_and_assistant.py`:** Verifies swapped coordinate normalization, live BIPAD/DHM alert relay + offline fallback, OpenAI-compatible LLM integration (grounded context injection), and grounded fallback assistant responses.

### Execution Command
```powershell
cd C:\Users\dell\.gemini\antigravity\scratch\ndi-crp
.\.venv\Scripts\pytest.exe -v
```
- **Observed Result:** `17 passed` (`backend/tests/`).

---

## 2. Frontend Component Test Suite (`Vitest`)
Tests live under `frontend/src/tests/App.test.tsx` using Vitest, JSDOM, and React Testing Library.

### Covered Scenarios
1. Overview Dashboard renders backend-supplied KPI values (`12,907`, `3,060`, `6,464`) and recent incident table rows.
2. API failure state displays accessible alert (`role="alert"`) and retry button when the backend returns `503`.
3. Interactive Nepal Map navigation mounts Leaflet map container and triggers filtered queries when changing Disaster Type (`disaster_type=Flood`).
4. Risk Analysis form submits `POST /api/predictions` and renders predicted tier badge plus mandatory educational disclaimer.
5. Live Alerts page renders relayed DANGER/WARNING station cards and AI Assistant drawer sends queries and renders grounded replies.

### Execution Command
```powershell
cd C:\Users\dell\.gemini\antigravity\scratch\ndi-crp\frontend
npm test
npm run build
```
- **Observed Result:** `5 passed` (`Test Files: 1 passed`), and `tsc -b && vite build` succeeded.
