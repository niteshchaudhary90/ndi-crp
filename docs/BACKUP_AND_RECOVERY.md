# Backup & Recovery Guide (NDI-CRP)

This document defines the mandatory backup, retention, restoration, and verification strategy protecting NDI-CRP source code, datasets, ML artifacts, configuration templates, and PostgreSQL data.

---

## 1. Backup Layers & Storage Locations
All local backups are stored **outside** the working repository at:
- **External Backup Root:** `C:\Users\dell\.gemini\antigravity\backups\ndi-crp\`
  - Project snapshots (`*.zip`)
  - PostgreSQL custom dumps (`db\*.dump`)
- **Off-site / Cloud Copy:** GitHub repository (source code, processed CSVs, docs, ML artifacts, migrations — **excluding `.env` and secrets**). For raw data (`data/raw/*.json`) and `.dump` files, periodically sync `C:\Users\dell\.gemini\antigravity\backups\ndi-crp\` to OneDrive, Google Drive, or an encrypted external USB drive.

---

## 2. How to Create Backups

### A. Git & GitHub Checkpoint (Code, Docs, Migrations, Processed Data, Model Artifacts)
```powershell
cd C:\Users\dell\.gemini\antigravity\scratch\ndi-crp
git status
git add <changed-files>
git commit -m "Describe milestone or change"
git push origin main
```

### B. Full Local Project ZIP Snapshot (Excludes `.venv`, `node_modules`, and `.env`)
```powershell
cd C:\Users\dell\.gemini\antigravity\scratch\ndi-crp
powershell -ExecutionPolicy Bypass -File .\scripts\backup_project.ps1 -Label "milestone_backup"
```

### C. PostgreSQL Database Backup (`pg_dump`)
Reads connection details safely from `.env` at runtime without hardcoding credentials:
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\backup_db.ps1
```
Output is saved as a compressed custom-format dump (`ndicrp_db_YYYYMMDD_HHMMSS.dump`) and immediately validated via `pg_restore --list`.

### D. Machine Learning & Data Backups
Included automatically in both Git checkpoints and `scripts/backup_project.ps1` snapshots:
- **ML Artifacts (`ml/artifacts/`):** `model_v1.0.0.joblib`, `decision_tree_v1.0.0.joblib`, `model_metadata_v1.0.0.json`, `district_feature_baselines_v1.0.0.json`
- **Evaluation Reports & Plots (`reports/figures/` & `data/reports/`):** `validation_report.json`, `DATA_VALIDATION_REPORT.md`, `eda_summary.json`, figures `01`–`07`
- **Datasets (`data/raw/` & `data/processed/`):** Original raw snapshots + retrieval timestamps (`bipad_retrieval_manifest.json`) + standardized CSVs (`incidents_cleaned.csv`, `districts.csv`, `municipalities.csv`, `environmental_stations.csv`).

---

## 3. Recommended Backup Schedule
| Asset | Frequency | Method |
| :--- | :--- | :--- |
| Source Code & Docs | Every completed feature / milestone | `git commit` + `git push` |
| Local Project ZIP | After every milestone or before major refactors | `scripts/backup_project.ps1` |
| PostgreSQL Database | Daily during active use + before schema migrations | `scripts/backup_db.ps1` |
| Off-site External Copy | Weekly | Copy backup folder to cloud/external drive (never upload `.env` publicly) |

---

## 4. How to Restore the Project
1. **From Git:**
   ```powershell
   git clone <YOUR_GITHUB_REPO_URL> ndi-crp
   cd ndi-crp
   python -m venv .venv
   .\.venv\Scripts\pip.exe install -r ml\requirements.txt
   cd frontend && npm ci
   ```
2. **From Local ZIP Backup:**
   ```powershell
   Expand-Archive -Path "C:\Users\dell\.gemini\antigravity\backups\ndi-crp\ndi-crp_YYYYMMDD_HHMMSS_label.zip" -DestinationPath "C:\restore\ndi-crp"
   ```
   Verify `.env` was NOT packaged inside the ZIP (`Test-Path C:\restore\ndi-crp\.env` returns `False`).

---

## 5. How to Restore PostgreSQL (`pg_restore`)
1. Ensure target database exists (or create a fresh DB as `postgres` admin):
   ```powershell
   & "C:\Program Files\PostgreSQL\16\bin\psql.exe" -U postgres -c "CREATE DATABASE ndicrp_db_restored OWNER ndicrp_user;"
   ```
2. Run the restore script (use `-Clean` only when replacing tables inside an existing database):
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\scripts\restore_db.ps1 -DumpFile "C:\Users\dell\.gemini\antigravity\backups\ndi-crp\db\ndicrp_db_YYYYMMDD_HHMMSS.dump" -TargetDb "ndicrp_db_restored"
   ```

---

## 6. How to Recover ML Models & Configuration
- **ML Models:** If `ml/artifacts/model_v1.0.0.joblib` is lost or corrupted, either copy from backup or deterministically retrain with `RANDOM_SEED = 42`:
  ```powershell
  .\.venv\Scripts\python.exe -m ml.train
  ```
- **Configuration (`.env`):** Copy `.env.example` to `.env`, set `POSTGRES_PASSWORD`, `DATABASE_URL`, and `CORS_ORIGINS`, and verify:
  ```powershell
  cd backend
  ..\.venv\Scripts\python.exe -c "from app.core.config import get_settings; print(get_settings().app_name)"
  ```

---

## 7. How to Verify Recovered Files
1. **Database Verification:** Confirm row counts match expected totals (`districts = 77`, `municipalities = 774`, `disaster_incidents = 12907`, `environmental_measurements = 967`, `data_sources = 4`).
2. **Backend & ML Verification:** Run `.\.venv\Scripts\pytest.exe -v` (expects `14 passed`).
3. **Frontend Verification:** Run `cd frontend && npm test && npm run build`.
4. **Live Health Check:** Query `GET http://127.0.0.1:8000/api/health` and confirm `{"status":"ok","database":"connected","model_loaded":true}`.
