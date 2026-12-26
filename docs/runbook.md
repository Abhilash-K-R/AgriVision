# AgriVision Production Operations Runbook

This document provides operational, deployment, troubleshooting, and incident response procedures for AgriVision across local development and production cloud environments (Render, Vercel, Neon PostgreSQL).

---

## Table of Contents
1. [Architecture & Deployment Overview](#1-architecture--deployment-overview)
2. [Zero-Downtime Deployment Lifecycle](#2-zero-downtime-deployment-lifecycle)
3. [Database Migrations & Rollback Procedures](#3-database-migrations--rollback-procedures)
4. [Local Full-Stack Operations](#4-local-full-stack-operations)
5. [Observability & Log Inspection](#5-observability--log-inspection)
6. [Incident Response Matrix & Common Errors](#6-incident-response-matrix--common-errors)

---

## 1. Architecture & Deployment Overview

```
[Farmer Mobile Browser / PWA]
          │
          ├── HTTPS ──▶ [Vercel Edge CDN] (Static React + Vite SPA)
          │
          └── HTTPS ──▶ [Render Web Service] (Python FastAPI Native Service)
                                  │
                                  ├── Local CPU: ONNX Runtime (10-class MobileNetV2)
                                  │
                                  └── TLS / SSL ──▶ [Neon Serverless PostgreSQL]
```

- **Frontend:** Hosted on Vercel Edge Network, continuous deployment from `main`.
- **Backend:** Native Python Web Service deployed to Render, running Python 3.11/3.14 with Uvicorn.
- **Database:** Serverless Neon PostgreSQL (SSL enforced, B-Tree indexes, async connection pooling).

---

## 2. Zero-Downtime Deployment Lifecycle

Render enforces rolling zero-downtime deployments using healthcheck gating:

1. **Build Phase:** Render pulls the latest Git commit, sets up the Python virtual environment, and installs pinned dependencies from `backend/requirements.txt`.
2. **Automated Migration Check:** Render executes the pre-deploy command: `alembic -c backend/alembic.ini upgrade head`.
3. **Pre-Warming & Startup:** `InferenceService.warmup()` runs a synthetic dummy tensor through ONNX Runtime, pre-allocating memory and kernel execution graphs before binding to `$PORT`.
4. **Readiness Probe Gating:** Render periodically polls `GET /api/v1/health`. Traffic is **only routed** to the new service instance once the endpoint returns HTTP 200 with `status: "healthy"` and `database_connected: true`.
5. **Graceful Drain:** The previous service instance finishes inflight requests and shuts down safely.

---

## 3. Database Migrations & Rollback Procedures

### Applying Migrations Locally
```bash
# Via virtual environment
.venv\Scripts\alembic -c backend/alembic.ini upgrade head
```

### Checking Migration History
```bash
.venv\Scripts\alembic -c backend/alembic.ini current
.venv\Scripts\alembic -c backend/alembic.ini history --verbose
```

### Rollback Playbook (Reverting a Broken Migration)
If a newly deployed migration causes application errors:
1. Revert the database schema by one revision locally or in staging:
   ```bash
   .venv\Scripts\alembic -c backend/alembic.ini downgrade -1
   ```
2. In production via Render Shell:
   ```bash
   alembic -c backend/alembic.ini downgrade <previous_revision_hash>
   ```
3. Roll back the Git deployment on Render dashboard by selecting the previous successful commit.

---

## 4. Local Full-Stack Operations

### Starting the Backend
```bash
# From repository root
.venv\Scripts\python -m uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

### Starting the Frontend
```bash
cd frontend
npm run dev
```

### Running Tests and Linting
```bash
# Backend Quality Suite
.venv\Scripts\ruff check backend/
.venv\Scripts\python -m mypy --config-file backend/pyproject.toml backend/app
.venv\Scripts\python -m pytest backend/tests --cov=backend/app --cov-report=term-missing --cov-fail-under=60

# Frontend Quality Suite
cd frontend
npm run lint
npm run build
```

---

## 5. Observability & Log Inspection

AgriVision emits single-line structured JSON logs formatted with `timestamp`, `level`, `logger`, `message`, and correlated `request_id`.

### Example Log Record
```json
{
  "timestamp": "2026-11-24T14:30:45.123456+00:00",
  "level": "INFO",
  "logger": "backend.app.api.router",
  "message": "Prediction completed",
  "request_id": "7e268a7a-694b-4ec5-a0bc-9d2235e2ba82",
  "predicted_class": "early_blight",
  "confidence": 0.88,
  "rejected": false
}
```

### Tracing a Request by ID
Every HTTP response carries the `X-Request-ID` header. To trace a farmer's scan across logs:
```bash
# Production cloud log filter (CloudWatch / Datadog / Render)
@request_id: "7e268a7a-694b-4ec5-a0bc-9d2235e2ba82"
```

### Real-Time Health & Operational Telemetry
- **Liveness & Readiness Probe:** `GET /api/v1/health`
  - Validates process uptime, ONNX model loading, SHA-256 checksum status, pre-warming state, and live PostgreSQL latency via `SELECT 1`.
- **Operational Metrics:** `GET /api/v1/metrics`
  - Reports request throughput, status code distributions (`2xx`, `4xx`, `5xx`), prediction acceptance ratios, and moving-window inference latency in ms.

---

## 6. Incident Response Matrix & Common Errors

| Symptom / Error | Root Cause | Immediate Remediation |
|---|---|---|
| `503 Service Unavailable: Database unavailable` | PostgreSQL connection pool failure or Neon compute cold start | Check `DATABASE_URL` connectivity. In production, retry after 5s or verify Neon project status. `/health` will report `database_connected: false`. |
| `413 Request Entity Too Large` | Client uploaded an image larger than 5 MB | Verify client-side compression (`compressImageForUpload`) is active in frontend. Backend strictly rejects files > 5 MB to prevent memory exhaustion. |
| `400 Bad Request: Malformed or corrupt image` | File content failed magic-byte MIME sniff (not authentic JPEG/PNG/WebP) or exceeds 16MP | Ensure client is uploading genuine raster photos, not renamed PDFs or decompression bombs. |
| `Model checksum verification failed` | SHA-256 hash of `ml/models/agrivision_mobilenetv2.onnx` does not match expected checksum | Artifact was corrupted during download/build. Re-export model from `ml/export_onnx.py`. In production, this fails fast on startup. |
| High inference latency (>2000ms) | Model session was not pre-warmed, or CPU throttling occurred on host | Check `pre_warmed` in `/health`. Ensure backend process has adequate CPU resources. |
