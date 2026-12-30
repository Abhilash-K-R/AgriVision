# Deployment Guide: AgriVision (Native Cloud Architecture)

Per [ADR 0018](adr/0018-pausing-docker-for-native-runtime-simplicity.md), AgriVision deploys using managed **native Python (Render)** and **static edge hosting (Vercel)** paired with **Neon Serverless PostgreSQL**—no Docker container daemon required.

---

## 1. Database (Neon PostgreSQL)
1. Create a PostgreSQL project on [Neon](https://neon.tech/) (`sslmode=require`).
2. Copy the connection URI (`postgresql://USER:PASSWORD@HOST/DBNAME?sslmode=require`).
3. Apply Alembic migrations once from your local environment (or during Render pre-deploy):
   ```bash
   # Ensure DATABASE_URL points to Neon
   alembic -c backend/alembic.ini upgrade head
   ```

---

## 2. Backend API (Render Native Python Web Service)
1. Create a new **Web Service** on [Render](https://render.com/) connected to your repository (Root Directory: `.`).
2. Configure **Runtime:** Python 3 (`3.12+`).
3. Set build & start commands:
   - **Build Command:** `pip install -r backend/requirements.txt`
   - **Pre-Deploy Command:** `alembic -c backend/alembic.ini upgrade head`
   - **Start Command:** `uvicorn backend.main:app --host 0.0.0.0 --port $PORT`
   - **Health Check Path:** `/api/v1/health`
4. Configure required Environment Variables:
   - `PYTHON_VERSION=3.12.8`
   - `ENVIRONMENT=production` (enforces fail-fast DB startup, fail-fast checksum verification, and HTTP 503 on DB write failures)
   - `DATABASE_URL=<Neon PostgreSQL connection string>`
   - `CORS_ORIGINS=https://your-vercel-app.vercel.app`
   - `EXPECTED_MODEL_CHECKSUM=b01894649ff355820534a8d297fe34e78cab1b3343b943d5218475f335c14680`
   - `LOG_FORMAT=json`
   - `LOG_LEVEL=INFO`
   - `CONFIDENCE_THRESHOLD=0.70`
   - `MAX_IMAGE_SIZE_MB=5`
   - `DATA_RETENTION_DAYS=90`

---

## 3. Frontend Web App (Vercel)
1. Sign into [Vercel](https://vercel.com/) and import your GitHub repository.
2. Configure settings:
   - **Framework Preset:** Vite
   - **Root Directory:** `frontend`
   - **Build Command:** `npm run build`
   - **Output Directory:** `dist`
3. Set Environment Variable:
   - `VITE_API_URL=https://your-render-backend.onrender.com`
4. Deploy and copy your Vercel origin URL back into Render's `CORS_ORIGINS`.

---

## 4. Post-Deploy Smoke Check
```bash
# Confirm live readiness, model checksum, pre-warming, and Neon DB latency
curl https://your-render-backend.onrender.com/api/v1/health
```
Ensure `"status": "healthy"`, `"model_loaded": true`, `"pre_warmed": true`, and `"database_connected": true`.
