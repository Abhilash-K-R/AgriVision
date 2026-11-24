# AgriVision Production Operations Runbook

This document provides operational, deployment, troubleshooting, and incident response procedures for AgriVision across local staging and production cloud environments (Render, Vercel, Neon PostgreSQL).

---

## Table of Contents
1. [Architecture & Deployment Overview](#1-architecture--deployment-overview)
2. [Zero-Downtime Deployment Lifecycle](#2-zero-downtime-deployment-lifecycle)
3. [Database Migrations & Rollback Procedures](#3-database-migrations--rollback-procedures)
4. [Container Operations (Docker Compose)](#4-container-operations-docker-compose)
5. [Observability & Log Inspection](#5-observability--log-inspection)
6. [Incident Response Matrix & Common Errors](#6-incident-response-matrix--common-errors)

---

## 1. Architecture & Deployment Overview

```
[Farmer Mobile Browser / PWA]
          │
          ├── HTTPS ──▶ [Vercel Edge CDN] (Static React + Vite SPA)
          │
          └── HTTPS ──▶ [Render Web Service] (Docker Container / FastAPI)
                                  │
                                  ├── Local CPU: ONNX Runtime (10-class MobileNetV2)
                                  │
                                  └── TLS / SSL ──▶ [Neon Serverless PostgreSQL]
```

- **Frontend:** Hosted on Vercel Edge Network, continuous deployment from `main`.
- **Backend:** Multi-stage Docker container deployed to Render, running Python 3.11 with non-root security boundaries (`appuser`, UID 10001).
- **Database:** Serverless Neon PostgreSQL (SSL enforced, B-Tree indexes, async connection pooling).

---

## 2. Zero-Downtime Deployment Lifecycle

Render and container orchestrators enforce rolling zero-downtime deployments using healthcheck gating:

1. **Build Phase:** Render pulls the latest Git commit and builds the multi-stage `backend/Dockerfile`. The `builder` stage compiles dependencies; the `runner` stage creates a lean image without build tools.
2. **Container Launch:** The new container starts with `python backend/entrypoint.py`.
3. **Automated Migration Check:** If `RUN_MIGRATIONS=true` (default), the entrypoint executes `alembic upgrade head` before binding the web port.
4. **Pre-Warming & Startup:** `InferenceService.warmup()` runs a synthetic dummy tensor through ONNX Runtime, pre-allocating memory and kernel execution graphs.
5. **Readiness Probe Gating:** Render periodically polls `GET /api/v1/health`. Traffic is **only routed** to the new container once the endpoint returns HTTP 200 with `status: "healthy"` and `database_connected: true`.
6. **Graceful Drain:** The previous container receives `SIGTERM`, finishes inflight requests within 30 seconds, and shuts down safely.

---

## 3. Database Migrations & Rollback Procedures

### Applying Migrations Locally
```bash
# Via virtual environment
alembic -c backend/alembic.ini upgrade head

# Or inside Docker Compose
docker compose exec backend alembic -c backend/alembic.ini upgrade head
```

### Checking Migration History
```bash
alembic -c backend/alembic.ini current
alembic -c backend/alembic.ini history --verbose
```

### Rollback Playbook (Reverting a Broken Migration)
If a newly deployed migration causes application errors:
1. Revert the database schema by one revision:
   ```bash
   # Revert last migration
   alembic -c backend/alembic.ini downgrade -1
   ```
2. In production via Render Shell / SSH:
   ```bash
   alembic -c backend/alembic.ini downgrade <previous_revision_hash>
   ```
3. Roll back the Git deployment on Render dashboard by selecting the previous successful commit.

---

## 4. Container Operations (Docker Compose)

### Local Full-Stack Startup
```bash
# Start all services (db, backend, frontend) with live healthchecks
docker compose up -d

# Check running status and health check state
docker compose ps

# Follow structured JSON logs across all services
docker compose logs -f backend
```

### Rebuilding Containers
```bash
# Force rebuild without cache after dependency updates
docker compose up -d --build
```

### Stopping Containers
```bash
# Gracefully stop services
docker compose down

# Stop and wipe database volume (WARNING: Destructive)
docker compose down -v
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
# Docker Compose log grep
docker compose logs backend | grep "7e268a7a-694b-4ec5-a0bc-9d2235e2ba82"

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
| `Model checksum verification failed` | SHA-256 hash of `ml/models/agrivision_mobilenetv2.onnx` does not match expected checksum | Artifact was corrupted during download/build. Rebuild container or re-export model from `ml/export_onnx.py`. In production, this fails fast on startup. |
| High inference latency (>2000ms) | Model session was not pre-warmed, or CPU throttling occurred on host | Check `pre_warmed` in `/health`. Verify host container has at least 1.0 dedicated CPU core. |
