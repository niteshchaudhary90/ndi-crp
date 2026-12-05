# Deployment Guide (NDI-CRP)

## 1. Local Docker Compose Deployment (Recommended Full-Stack Packaging)
All three services (`db` PostgreSQL 16, `backend` FastAPI + Alembic + auto-seed, `frontend` Nginx serving React production build) are defined in `docker-compose.yml`.

### Prerequisites
- Docker Desktop installed and running.
- `.env` configured from `.env.example` with a strong `POSTGRES_PASSWORD` (do not commit `.env`).

### Build & Run
```powershell
cd C:\Users\dell\.gemini\antigravity\scratch\ndi-crp
docker compose up --build -d
```
- **Frontend UI:** `http://localhost:5173`
- **Backend API & Swagger Docs:** `http://localhost:8000/docs`
- **Verify Health:** `curl http://localhost:8000/api/health`

To stop containers safely without deleting PostgreSQL data volume:
```powershell
docker compose down
```

---

## 2. Cloud Hosting Guide (Render + Vercel)
External cloud deployment requires your personal Render, Vercel, and GitHub accounts (not executed automatically without your credentials).

### A. Push Repository to GitHub
```powershell
git remote add origin https://github.com/<YOUR_USERNAME>/ndi-crp.git
git push -u origin main
```
Ensure `.env` is NOT tracked (`git ls-files .env` must return empty output).

### B. Backend & PostgreSQL on Render
1. Create a **Managed PostgreSQL** instance on Render and copy its **Internal/External Database URL** (use `postgresql+psycopg2://...` prefix).
2. Create a **Web Service** on Render connected to your GitHub repo:
   - **Runtime:** Docker (`Dockerfile Path: backend/Dockerfile`) OR Python 3.12
   - **Environment Variables:**
     - `DATABASE_URL=<Render PostgreSQL URL with postgresql+psycopg2://>`
     - `CORS_ORIGINS=https://<your-vercel-app>.vercel.app`
     - `MODEL_ARTIFACTS_DIR=/app/ml/artifacts`
     - `ACTIVE_MODEL_VERSION=v1.0.0`
     - `APP_ENV=production`
     - `DEBUG=false`
3. Verify `/api/health` returns `{"status":"ok","database":"connected","model_loaded":true}`.

### C. Frontend on Vercel
1. Import the same GitHub repository in **Vercel** and set **Root Directory** to `frontend`.
2. Framework Preset: **Vite** (`Build Command: npm run build`, `Output Directory: dist`).
3. Add Environment Variable:
   - `VITE_API_BASE_URL=https://<your-render-backend>.onrender.com`
4. Deploy and verify dashboard loads live PostgreSQL data without CORS errors.
