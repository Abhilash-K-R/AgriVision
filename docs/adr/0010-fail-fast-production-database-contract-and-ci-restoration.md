# ADR 0010: Fail-Fast Production Database Contract and CI Restoration

## Status
Accepted

## Context
In early local prototypes, the FastAPI backend caught database persistence failures with `logger.warning(...)`, allowing `/predict` to return a 200 diagnosis even when PostgreSQL was unreachable. While helpful for local offline frontend testing without Docker or Postgres, this silent fallback is dangerous in production: if the database goes down on Render, user feedback and historical audit trails are silently lost while the service appears operational.

Additionally, GitHub Actions CI was previously shelved due to personal access token permission limitations, and dataset provenance lacked explicit per-class counts in version-controlled documentation.

## Decisions
1. **Environment-Aware Database Fail-Fast Contract:**
   - In `development` mode (`settings.environment != "production"`), database write failures are caught and logged as warnings, allowing offline frontend and API testing.
   - In `production` mode (`settings.environment == "production"`), any database failure during `/predict`, `/feedback`, or `/history` immediately logs an error and raises an `HTTP 503 Service Unavailable`.
   - The `/health` endpoint actively executes `SELECT 1` via SQLAlchemy and marks `status: "degraded"` if the database is unreachable in production.
2. **CI Restoration:**
   - Restored `.github/workflows/ci.yml` with separate `backend-quality` (Ruff, Mypy, Pytest) and `frontend-quality` (npm ci, TypeScript check, Vite build) jobs.
   - Un-ignored `.github/` in `.gitignore`.
3. **Dataset Provenance Documentation:**
   - Standardized `docs/data/README.md` and `ml/README.md` with verified class counts (1,591 Healthy, 1,000 Early Blight, 1,909 Late Blight), CC BY-SA 4.0 license, fixed seed 42, and download date (2026-11-07).

## Trade-offs Considered
- **Option A (Silent Fallback in Production):** Maximizes uptime for raw prediction at the cost of silent telemetry loss, missing feedback, and inability for cloud monitors to detect broken database connections.
- **Option B (Fail-Fast in Production - Accepted):** Strictly honors data integrity contracts. In production, if persistent state fails, the system signals failure immediately so that cloud alerting, load balancers, and on-call engineers are notified.

## Consequences
- Production deployments will immediately surface database connection failures to cloud monitoring and users with clear 503 status codes.
- Local developers can continue testing image classification without a running PostgreSQL instance.
- CI pipeline will automatically guard against regressions on every PR to `main` and `dev`.

