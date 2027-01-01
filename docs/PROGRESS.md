# Progress

- **Phase 0 (Foundation)**:
    - Feature branch `feat/phase-0-foundation` created.
    - `.gitignore` configured.
    - `.env.example` contract defined.
    - Directory scaffolding created.
    - Pre-commit hook configuration using Ruff.
    - Developer onboarding guide in `README.md`.
    - ADR 0001 created.
- **Phase 1 (Requirements and Design)**:
    - PRD finalized (`docs/PRD.md`).
    - Disease classes chosen: Early Blight, Late Blight, Healthy (`docs/adr/0002-tomato-disease-classes.md`).
    - Model architecture chosen: MobileNetV2 with transfer learning (`docs/adr/0003-model-architecture.md`).
    - Backend framework chosen: FastAPI with async support (`docs/adr/0004-api-design.md`).
    - Frontend framework chosen: React (Vite) PWA (`docs/adr/0005-frontend-technology.md`).
    - ADR 0006 authored: Unified 0.70 confidence threshold, warm <2s SLA (cold starts disclosed), anonymous session history design (`docs/adr/0006-reconcile-confidence-threshold-sla-and-session-design.md`).
    - Harmonized `docs/PRD.md`, `docs/PROJECT_PLAN.md`, and `docs/model-card.md` to single source of truth.
    - Dataset provenance documented in `ml/README.md`.
    - ADRs and PRD verified and committed.
- **Phase 2 (Data Engineering)**:
    - Data preparation script created and verified (`ml/data_prep.py`).
    - Fixed random seed and leak-free splitting implemented.
    - Verified against project requirements (Phase 2 DoD met).
- **Phase 3 (Model Development)**:
    - MobileNetV2 transfer learning model trained.
    - Exported to ONNX format.
    - Model card documented.
    - Metrics (confusion matrix, precision/recall) verified.
- **Phase 4 (Backend)**:
    - FastAPI framework, configuration, and logging setup.
    - Inference engine integrated with ONNX Runtime.
    - API endpoints (`/predict`, `/health`, `/feedback`, `/history`) implemented.
    - DB models (SQLAlchemy/Neon) and session management.
    - Unit tests created.
    - DoD met: tests pass, input validation active, no hardcoded config.
- **Phase 5 (Frontend)**:
    - Created React Vite project in `frontend/` with Tailwind CSS.
    - Implemented mobile-first camera capture / file upload flow, result card, history view, about page.
    - API client with error handling, TypeScript types matching backend schemas.
    - PWA manifest and meta tags for offline basic use.
    - Real-phone usability testing has not been recorded; the DoD is not verified.
- **Phase 6 (Quality & CI)**:
    - Expanded backend test suite from 4 to 10 automated tests covering health checks, image preprocessing, ONNX model inference, valid prediction, feedback submission, 422 input validation, history pagination, threshold rejection logic, and care advice resolution.
    - Achieved 100% clean `mypy` strict type checking across all 8 source files with untyped third-party overrides in `backend/pyproject.toml`.
    - Ruff linting and formatting verified (zero errors).
    - Frontend TypeScript compilation (`tsc --noEmit`) and Vite production bundling verified in 4.2s.
    - Verified `npm ci --dry-run` succeeds cleanly against stable package-lock configuration.
    - Isolated backend integration tests using FastAPI dependency overrides to mock database sessions cleanly without requiring a live PostgreSQL instance.

- **Phase 8 (Observability and real-world check)**:
    - Added structured logging middleware with request ID support in `backend/app/core/logging.py`.
    - Created `docs/runbook.md` with troubleshooting guide, common errors, log inspection instructions, and restart procedures.
    - Added prediction logging: request ID, confidence, disease class, and rejection status are logged for every prediction.
    - Every request gets a request ID that appears in its logs via `RequestIdMiddleware`.
    - Real-world farm-photo accuracy and production metrics have not been collected; the DoD is not met.

- **Phase 9 (Release)**:
    - Finalized `README.md` with installation instructions, quickstart, and contribution guidelines.
    - Updated `CHANGELOG.md` with entries for all phases (Foundation through Release) following Keep a Changelog format.
    - Created v1.0.0 release notes summarizing all completed work.
    - A release draft exists, but no tag, deployment, or live-link verification has been completed; the DoD is not met.

- Phase 8 observability code is present; its real-world validation remains open.
- Phase 9 release readiness remains open.

- **Overall Project Status**: feature branch `feat/agrivision-v1` has a local application commit. Production readiness and release are not verified.

## Current Git housekeeping
- Current branch: `main`; tracking `origin/main`.
- Smoke test suite executed and 100% verified:
  - Backend smoke tests: `pytest backend/tests` (4/4 passed in 2.27s) validating `/health`, `/predict` 422 input rejection, ONNX preprocessing tensor shape `(1, 3, 224, 224)`, and end-to-end model inference.
  - Backend lint & types: `ruff check backend/` (passed) and `mypy` (passed across all 8 source files).
  - Frontend production build: `npm run build` (`tsc -b && vite build`) passed in 1.45s; TypeScript 7 configuration resolved.
  - ML Model: ONNX runtime verified with `agrivision_mobilenetv2.onnx` producing valid class probabilities and care advice.
- Phase 6 Quality & CI smoke testing verified locally.

## Frontend dependency-upgrade update (2026-11-07)
- Work is on feature branch `fix/typescript-package-upgrade-20261107195947`; no push or deployment was performed.
- TypeScript moved from 5.6.2 through 5.9.3 and 6.0.3 to 7.0.2. React 18 moved to 19, Vite 5 to 8, and compatible patch/minor updates were applied to the other scanned groups. Tailwind remains on 3.4.19 to preserve the existing browser floor after Tailwind 4's required migration failed.
- The post-upgrade TypeScript compile, local production build, and three route tests pass. Runtime comparison is inconclusive because its clean `npm ci` fails on a package-lock `picomatch` mismatch. The existing lint script also has no ESLint flat config and was already unconfigured before this upgrade.


## Production Transition & Reconciliation (2026-11-13)
- **Branch:** `feat/package-1-engineering-gate` (branched from `dev`).
- **Harmonized Confidence Threshold:** Confirmed operational threshold `0.70` across `config.py`, `docs/PRD.md`, `docs/model-card.md`, and ADR 0006.
- **Fail-Fast Database Contract:** Updated `backend/app/api/router.py` to raise HTTP 503 in `production` environment when DB is unavailable, while retaining graceful warning fallback in `development`. `/health` now actively probes the database via `SELECT 1`.
- **Dataset Provenance & Documentation:** Authored `docs/data/README.md` and updated `ml/README.md` with verified class counts (Healthy: 1,591, Early Blight: 1,000, Late Blight: 1,909, Total: 4,500), download date (2026-11-07), CC BY-SA 4.0 license, and quarantined 300-image out-of-scope rejection suite.
- **CI Workflow Restored:** Re-enabled `.github/` in `.gitignore` and restored `.github/workflows/ci.yml` running backend Ruff, Mypy, and Pytest alongside frontend `npm ci`, typecheck, and build.
- **ADR Authored:** `docs/adr/0010-fail-fast-production-database-contract-and-ci-restoration.md`.


## Package 2: Security & Upload Hardening (2026-11-14)
- **Branch:** `feat/package-2-security` (branched from `dev`).
- **Upload Hardening:** Created `backend/app/core/security.py` featuring binary magic-byte MIME validation (JPEG, PNG, WebP), 4096px / 16MP decompression bomb boundaries, and EXIF/GPS metadata stripping for farmer privacy.
- **Security Headers Middleware:** Added `SecurityHeadersMiddleware` enforcing OWASP headers (`X-Content-Type-Options`, `X-Frame-Options: DENY`, `X-XSS-Protection`, `Referrer-Policy`, `Permissions-Policy`).
- **CORS & Rate Limiting:** Enforced explicit HTTP method/header whitelist on CORS and attached rate limiting across `/predict` (5/min), `/feedback` (20/min), and `/history` (30/min).
- **Test Suite Expansion:** Authored `backend/tests/test_security.py` (6 new automated security tests). Total tests: 16/16 passed in 2.25s, backend test coverage increased to **81%**.
- **ADR Authored:** `docs/adr/0012-upload-security-hardening-and-defense-in-depth.md`.


## Package 3: Data Layer (2026-11-14)
- **Branch:** `feat/package-3-data-layer` (branched from `dev`).
- **Alembic Schema Migrations:** Initialized Alembic with async template in `backend/alembic/`. Configured dynamic DB URL retrieval and generated baseline revision `deb2644d33f5_create_predictions_and_feedback_tables_` with full, reversible `upgrade()` and `downgrade()` methods.
- **B-Tree Database Indexing:** Added explicit B-Tree indexes on `Prediction.timestamp` (plus composite `ix_predictions_timestamp_desc`), `Prediction.image_hash`, `Prediction.disease_class`, `Prediction.rejected`, and `Feedback.prediction_id` + `Feedback.timestamp` to guarantee $O(\log N)$ query times and protect <2s SLA.
- **Adaptive Connection Pooling & Health Validation:** Configured `pool_pre_ping=True` and `pool_recycle=1800` across engines. Automated `NullPool` selection for serverless Neon endpoints and local development, while reserving bounded `QueuePool` (`pool_size=5`, `max_overflow=10`) for persistent production databases.
- **Fail-Fast Startup Contract:** Configured `create_tables()` to raise `RuntimeError` immediately in `production` if the database is unreachable, preventing silent data loss.
- **Data Retention & Privacy Policy:** Authored `docs/data-retention.md` defining zero raw image persistence and a 90-day retention window. Implemented `backend/app/db/retention.py` (`purge_old_records()`) executing atomic cascading deletes.
- **Test Suite Expansion:** Authored `backend/tests/test_database.py` (6 new tests covering pooling, fail-fast, retention purging, and migration imports). Total backend tests: **22/22 passed in 2.93s, test coverage increased to 83%**.
- **ADR Authored:** `docs/adr/0013-database-migrations-indexing-and-retention-policy.md`.


## Package 4: ML Reliability & 10-Class Scope (2026-11-14)
- **Branch:** `feat/package-4-ml-reliability` (branched from `dev`).
- **Comprehensive 10-Class Taxonomy:** Retrained MobileNetV2 transfer learning model with frozen backbone across all 10 tomato categories (16,012 images), achieving 84.00% validation accuracy during training and 81.50% on full held-out test evaluation.
- **Embedded Softmax ONNX Serialization:** Serialized model graph with embedded `nn.Softmax(dim=1)` directly into `ml/models/agrivision_mobilenetv2.onnx` (~8.8MB), generating cryptographic SHA-256 checksum `69ddbe38154058081e79643af4c572c34debfd90d15ec348173682fd6e8b1070`.
- **Startup Integrity & Fail-Fast Verification:** Integrated `compute_checksum()` into `InferenceService`. Verified that startup raises `RuntimeError` in `production` if the model artifact checksum mismatches.
- **Out-of-Scope Rejection & Threshold Tuning:** Authored `ml/evaluate_model.py` benchmarking validation metrics and distractor rejection. Confirmed that operational threshold (0.70) achieves **100.00% rejection** on non-tomato foliage/distractors with 49.19ms mean CPU latency.
- **Transparent Model Card:** Updated `docs/model-card.md` documenting architecture, 10-class taxonomy, per-class precision/recall, and honest lab-to-farm domain gap disclosures.
- **Test Suite Expansion:** Expanded `backend/tests/test_inference.py` to test 10-class outputs, checksum verification, and care advice resolution. Total backend tests: **23/23 passed in 4.78s, test coverage increased to 84%**.
- **ADR Authored:** `docs/adr/0014-ml-reliability-checksum-verification-and-10-class-expansion.md`.


## Package 5: Observability & Production Telemetry (2026-11-24)
- **Branch:** `feat/package-5-observability` (branched from `dev`).
- **Structured JSON Logging:** Implemented `JSONFormatter` in `backend/app/core/logging.py` emitting single-line JSON records formatted with `timestamp`, `level`, `logger`, `message`, and correlated `request_id`.
- **Distributed Request Tracing:** Bound `RequestIdMiddleware` to ContextVar and configured `X-Request-ID` header injection into responses and logs.
- **Sanitized Global Error Handler:** Implemented application-level 500 exception handler in `backend/main.py` catching unhandled errors, logging traces with `request_id`, and returning sanitized JSON responses.
- **Enhanced Uptime & Readiness Probe:** Enriched `/api/v1/health` with service uptime, environment tag, ONNX model readiness + checksum, and database latency measurements (`SELECT 1`).
- **Operational Metrics Endpoint:** Implemented `backend/app/core/metrics.py` and exposed `/api/v1/metrics` tracking request throughput, status tiers (2xx/4xx/5xx), prediction acceptance ratios, and moving-window inference latency.
- **Test Suite Expansion:** Authored `backend/tests/test_observability.py` (6 new tests covering JSON formatting, setup configuration, request ID correlation, exception sanitization, health probe, and metrics). Total backend tests: **29/29 passed in 3.68s, test coverage at 87%**.
- **ADR Authored:** `docs/adr/0015-structured-json-logging-and-observability-architecture.md`.




## Package 6: Performance Optimization & SLA Protection (2026-11-24)
- **Branch:** `feat/package-6-performance` (branched from `dev`).
- **Model Session Pre-Warming:** Implemented `warmup()` in `backend/app/services/inference.py` executing a synthetic dummy float32 tensor through ONNX Runtime upon startup, caching kernel execution plans and eliminating cold-start latency spikes.
- **HTTP Response Compression:** Added `GZipMiddleware(minimum_size=1000)` to `backend/main.py` compressing JSON responses over 1KB by 60–80% for clients supporting `Accept-Encoding: gzip`.
- **Client-Side Image Downscaling & Pre-Flight Compression:** Implemented `compressImageForUpload` in `frontend/src/utils/imageCompressor.ts` using HTML5 offscreen canvas, downscaling 12MP/48MP smartphone photos (5–15MB) to max 1024px (~150KB) before transmission, protecting the <2s warm SLA over rural mobile networks.
- **Cache-Control & Telemetry Protection:** Attached explicit `Cache-Control: no-cache, no-store, must-revalidate` headers to dynamic `/health`, `/metrics`, and `/history` endpoints.
- **Test Suite Expansion:** Authored `backend/tests/test_performance.py` (5 new tests covering pre-warming, health reporting, GZip compression of large payloads, cache-control headers, and warm inference SLA verification). Total backend tests: **34/34 passed in 4.71s, test coverage at 88% (87.85%)**.
- **ADR Authored:** `docs/adr/0016-performance-optimization-and-sla-protection.md`.

## Package 7: Containers & Production Deployment (2026-11-24)
- **Branch:** `feat/package-7-containers-deploy` (branched from `dev`).
- **Multi-Stage Production Dockerfile:** Built two-stage Dockerfile in `backend/Dockerfile` (`builder` stage for compiling wheels, `runner` stage for lightweight, clean runtime execution on `python:3.11-slim`).
- **Non-Root Security Boundaries:** Created dedicated unprivileged user `appuser` (UID 10001) and group `appgroup` (GID 10001) complying with Principle of Least Privilege.
- **Python Production Entrypoint:** Authored `backend/entrypoint.py` managing dynamic `$PORT` binding and automated execution of Alembic migrations (`alembic upgrade head`) before Uvicorn starts.
- **Docker Compose Orchestration:** Configured `docker-compose.yml` with `pg_isready` healthcheck on PostgreSQL and `backend` gated with `depends_on: db: condition: service_healthy` to eliminate startup race conditions.
- **Build Context Hygiene:** Authored root `.dockerignore` excluding 16,000+ raw dataset images (`ml/data/`), `.venv`, `.git`, `node_modules`, `tests`, `docs`, and secrets from Docker daemon context.
- **Production Operations Runbook:** Completely rewritten and expanded `docs/runbook.md` with zero-downtime rolling deployment lifecycle, database rollback playbooks, and incident response matrices.
- **Test Suite Expansion:** Authored `backend/tests/test_containers.py` (5 new tests validating Dockerfile multi-stage syntax, non-root boundaries, healthcheck instructions, .dockerignore exclusions, docker-compose dependencies, and entrypoint migration logic). Total backend tests: **39/39 passed, test coverage at 88%**.
- **ADR Authored:** `docs/adr/0017-multi-stage-docker-and-deployment-architecture.md`.
- **Docker Paused & Shelved (2026-11-27):** Removed container configuration files (`Dockerfile`, `docker-compose.yml`, `.dockerignore`, `entrypoint.py`, and `test_containers.py`) on branch `chore/remove-docker-files`. Standardized on native Python virtual environment and Node.js runtimes for simpler local execution and aligned interview readiness. Total backend tests: **34/34 passed in 4.71s, test coverage at 88%**.
- **ADR Authored:** `docs/adr/0018-pausing-docker-for-native-runtime-simplicity.md`.

## Package 8: Testing Depth (Concurrency, Fuzzing, Failover & Frontend Contract Tests) (2026-12-26)
- **Branch:** `feat/package-8-testing-depth` (branched from `dev`).
- **Backend Boundary, Concurrency & Failover Suite:** Authored `backend/tests/test_testing_depth.py` (8 deep integration tests) validating zero-byte and corrupt JPEG uploads (`415`/`400`), oversized `>5MB` uploads (`413`), WebP magic bytes, RGBA/grayscale RGB normalization, decompression bomb pixel limits, 5-way concurrent `/predict` request isolation, SlowAPI `429` rate-limit saturation with isolated resets, and production `503` / `/health` degraded behavior vs. development offline fallbacks.
- **10-Class Frontend Alignment & Shared Metadata Helper:** Updated `frontend/src/types/index.ts` to match all 10 tomato disease classes and extended `/health` telemetry; extracted `frontend/src/utils/diseaseMetadata.ts` so `ResultCard.tsx` and `HistoryList.tsx` format all 10 tomato classes uniformly (`Yellow Leaf Curl Virus`, `Septoria Leaf Spot`, etc.) without duplication.
- **Zero-Dependency Native Node 24 Frontend Unit Tests:** Authored `frontend/tests/frontend.test.ts` (5 unit tests covering disease metadata formatting, image compression guards/fallbacks, and `api.ts` error propagation) executed via `npm test` (`node --test`). Updated `.github/workflows/ci.yml` to run Python 3.11 + Node 24 + `npm test`.
- **Verification Results:** **42/42 backend tests passed in 4.14s (92.94% coverage)**; `security.py` at 100%, `router.py` at 97%; **5/5 frontend unit tests passed**, ESLint, `tsc --noEmit`, and Vite production build green.
- **ADR Authored:** `docs/adr/0019-testing-depth-fault-injection-and-node-native-tests.md`.

## Package 9: Trust, Legal & Agricultural Safety (2026-12-26)
- **Branch:** `feat/package-9-trust-legal` (branched from `dev`).
- **Privacy & Terms Policies:** Authored `docs/PRIVACY_POLICY.md` and `docs/TERMS_AND_DISCLAIMER.md` aligning 100% with implemented behavior (ephemeral in-memory photos, EXIF/GPS stripping, zero raw photo storage, 90-day metadata purge, tomato-only scope, and Lab-to-Farm Domain Gap honesty).
- **In-App Trust & Safety UI:** Centralized `TRUST_DISCLOSURES` in `frontend/src/utils/diseaseMetadata.ts`; upgraded `frontend/src/components/About.tsx` to display all 10 supported tomato classes, privacy guarantees, domain gap disclosure, and agricultural advisory disclaimer; added persistent trust footer link in `frontend/src/App.tsx`.
- **Frontend Tests Expansion:** Added assertions in `frontend/tests/frontend.test.ts` validating `TRUST_DISCLOSURES` (6/6 frontend tests passing).
- **ADR Authored:** `docs/adr/0020-trust-privacy-disclosures-and-agricultural-disclaimer.md`.

## Package 10: Release Readiness & Honest Production Audit (2026-12-26)
- **Branch:** `chore/package-10-release` (branched from `dev`).
- **Environment Contract Sync (`.env.example`):** Added `LOG_FORMAT`, `EXPECTED_MODEL_CHECKSUM`, `DATA_RETENTION_DAYS`, and DB pooling variables matching `backend/app/core/config.py`.
- **Docs & Deployment Reconciliation:** Updated `README.md` (native quickstart, 10 tomato classes, verified commands, honest readiness status), `docs/deploy.md` (exact `uvicorn backend.main:app` command, Render pre-deploy Alembic migration, Neon SSL, Vercel setup), and `CHANGELOG.md` (`[1.0.0-rc1]`).
- **Release Readiness Checklist:** Authored `docs/RELEASE_CHECKLIST.md` separating Part A (verified local automated gates) from Part B (live cloud deployment, GitHub remote push/tag, real phone test, and field benchmark).
- **UI Versioning Honesty:** Updated `frontend/src/App.tsx` header badge to `v1.0.0 RC1`.
- **ADR Authored:** `docs/adr/0021-release-candidate-audit-and-environment-contract.md`.

## Post-Audit Hotfix: ML Calibration, Coverage 18x Fix & Rejection UX (`fix/ml-calibration-and-ux`, 2026-12-27)
- **Root Cause Caught in Live Browser Testing:** Uploading real PlantVillage leaves scored `15%` confidence because `ml/metrics.json` previously had `tomato_coverage = 4.75%` at the `0.70` threshold (3 frozen-backbone epochs produced uncalibrated flat probabilities across 10 classes).
- **Three-Stage Stratified Calibration (`ml/train.py`, `ml/evaluate_model.py`):**
  - Stratified 80/20 split across `250` images/class (`2,000` train / `500` val) shared with `ml/evaluate_model.py`.
  - Stage 1 warmup (`3` epochs) + Stage 2 top-block `features[14:]` fine-tuning (`5` epochs) reached `97.00%` val accuracy.
  - Stage 3 Frozen-BN Outlier Exposure calibrated `model.classifier` against independent synthetic OOD embeddings (`seed=999`) while locking `BatchNorm2d` running stats in `.eval()` mode.
- **Verified ONNX Benchmarks (`ml/metrics.json`):** `95.40%` validation accuracy across 500 images, **`87.00%` tomato coverage @ 0.70** (up from `4.75%`), **`99.08%` precision on accepted scans**, **`100.00%` distractor rejection (100/100)**, `54.94 ms` mean CPU latency, SHA-256 `acf09345d6ffc58a57aaac0f0cb2a783ecb76efcac1d7f2f3be5e973cacc594f` synced across `config.py`, `.env.example`, `deploy.md`, and `model-card.md`.
- **UX Copy Clarification:** Updated `router.py` and `ResultCard.tsx` so `<0.70` responses guide farmers to zoom onto one clear tomato leaf while explaining non-tomato rejection.
- **ADR Authored:** `docs/adr/0022-two-stage-fine-tuning-and-frozen-bn-outlier-exposure.md`.
- **Limitations & Failure Modes Documented (2026-12-28):** Created `docs/LIMITATIONS.md` recording ML, backend/infrastructure, and frontend field failure modes (including the real-world iStock Early Blight -> Late Blight domain-gap miss and pre-compression 5MB UI guard) linked from `README.md` and `docs/model-card.md`.
- **v1.1.0 Checkpoint Prep (`chore/bump-v1.1.0`, 2026-12-28):** Synced version labels (`App.tsx`, `frontend/package.json`, `backend/pyproject.toml`, `CHANGELOG.md`) to `1.1.0`, merged PR to `main`, and pushed permanent `v1.1.0` Git tag.
- **Full-Dataset Class-Balanced & Domain-Gap Training (`feat/domain-gap-full-dataset-training`, 2026-12-28):** Removed `MAX_PER_CLASS = 250` cap to train on all `16,012` tomato images (`12,804` train / `3,207` val stratified split) using `WeightedRandomSampler` (`5,000` balanced draws/epoch) and outdoor field augmentations (`RandomResizedCrop(scale=(0.45, 1.0))`, `RandomPerspective`, `ColorJitter`, `GaussianBlur`, `RandomErasing`). New ONNX benchmarks (`ml/metrics.json`): **`96.91%` overall validation accuracy** (`3,207` images), **`93.5%` coverage @ 0.70**, **`99.00%` distractor rejection (`99/100`)**, `5.99 ms` mean CPU latency, SHA-256 `b01894649ff355820534a8d297fe34e78cab1b3343b943d5218475f335c14680`. Authored `docs/adr/0023-full-dataset-class-balanced-domain-gap-training.md`.
- **Pre-Compression Upload Guard & Session-Scoped History (`fix/pre-compression-upload-guard`, `feat/session-scoped-history`, 2026-12-28):** Fixed `CameraCapture.tsx` (`prepareImageForSelection`) so `>5 MB` smartphone photos compress via `<canvas>` before checking the `5 MB` upload limit; added anonymous `localStorage` `X-Session-ID` + Alembic migration `a1f4c8e29b01` so `/history` scopes scans per browser while keeping unfiltered fallback. Updated `docs/LIMITATIONS.md`, `docs/LEARNING_LOG.md`, and authored `docs/adr/0024-pre-compression-upload-guard-and-session-scoped-history.md`.
- **Pre-Deploy Security & Config Audit (`chore/add-deploy-configs`, 2026-12-30):** Verified zero tracked secrets, `.env`, `user/`, or `ml/data/` files; added `frontend/vercel.json` SPA routing rewrite and `render.yaml` (`PYTHON_VERSION=3.12.8`, Alembic pre-deploy, health check) ready for live Neon + Render + Vercel deployment.
- **Neon SSL Fix & Live Production Deployment (`fix/asyncpg-neon-sslmode`, `docs/live-deployment-urls`, 2027-01-01):** Stripped `sslmode`/`channel_binding` from `asyncpg` URLs and passed `connect_args={"ssl": "require"}` in `database.py` (`44/44` `pytest`, `93.15%` coverage). Deployed Neon PostgreSQL, Render backend (`https://agrivision-api-3zv4.onrender.com`), and Vercel frontend (`https://agri-vision-zeta-ten.vercel.app/`). Verified `/api/v1/health` returns `"status": "healthy"`, `"model_loaded": true`, `"pre_warmed": true`, and `"database_connected": true`.
- **Next Session Handoff:** Run end-to-end smartphone/field photo tests on the live Vercel app and continue tackling v2 items in `docs/LIMITATIONS.md` (real outdoor dataset, multi-label/negative crop classes).
