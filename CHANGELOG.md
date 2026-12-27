# Changelog

All notable changes to **AgriVision** are documented in this file following [Keep a Changelog](https://keepachangelog.com/en/1.0.0/) and [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [1.1.0] - 2026-12-28 (Local Checkpoint Before Limitations & v2 Improvements)

### Added & Changed
- **ML Calibration & Coverage Fix (`ml/train.py`, `ml/evaluate_model.py`):** Replaced 3-epoch frozen-backbone training (`4.75%` real-leaf coverage) with two-stage fine-tuning + Frozen-BN Outlier Exposure (`95.40%` validation accuracy across 500 held-out samples, `87.00%` tomato coverage @ `0.70`, `99.08%` accepted precision, `100.00%` out-of-scope distractor rejection).
- **UX Guidance (`router.py`, `ResultCard.tsx`):** Clarified `<0.70` inconclusive/rejection guidance to prompt zooming onto one clear tomato leaf while explaining non-tomato safety rejection.
- **Limitations & Failure Modes (`docs/LIMITATIONS.md`):** Documented known ML (Lab-to-Farm Domain Gap, dual-infection blindness, crop lookalikes), backend/infra (cold starts, CGNAT rate limits, in-memory metrics, manual retention trigger), and frontend (`5 MB` pre-compression check, online-only inference) failure modes.
- **Version Sync (`v1.1.0`):** Aligned `frontend/src/App.tsx` badge, `frontend/package.json`, and `backend/pyproject.toml` to `1.1.0` as a clean rollback checkpoint before tackling limitations locally.

---

## [1.0.0-rc1] - 2026-12-26 (Verified Locally; Live Cloud & Field Testing Pending)

### Added
- **Package 1 (Engineering Gate & Scope Harmonization):** Restored GitHub Actions CI (`ci.yml`), harmonized operational threshold (`0.70`), fail-fast DB contract in production, and dataset provenance (`docs/data/README.md`).
- **Package 2 (Security & Upload Hardening):** Added binary magic-byte MIME validation (JPEG/PNG/WebP), 4096px / 16MP decompression bomb checks, EXIF/GPS metadata stripping (`backend/app/core/security.py`), SlowAPI rate limiting, strict CORS whitelist, and OWASP security headers.
- **Package 3 (Data Layer & Privacy Minimization):** Added Alembic migrations (`deb2644d33f5`), B-Tree indexes (`timestamp DESC`, `image_hash`, `disease_class`), adaptive connection pooling (`pool_pre_ping`), and automated 90-day cascading purge (`backend/app/db/retention.py`).
- **Package 4 & Calibration Fix (`ml/train.py`):** Trained two-stage 10-class tomato MobileNetV2 with Frozen-BN Outlier Exposure (`95.40%` validation accuracy across 500 images, `87.00%` real-leaf coverage & `100.00%` out-of-scope rejection at `0.70`), exported ONNX model with embedded Softmax, and added SHA-256 startup verification.
- **Package 5 (Observability & Telemetry):** Added `JSONFormatter`, `RequestIdMiddleware` (`ContextVar` + `X-Request-ID`), sanitized 500 error handler, enriched `/api/v1/health`, and `/api/v1/metrics` counters.
- **Package 6 (Performance & `<2s` SLA Protection):** Added ONNX startup `warmup()`, `GZipMiddleware(minimum_size=1000)`, dynamic `Cache-Control: no-store` headers, and client-side `<canvas>` photo downscaling (`frontend/src/utils/imageCompressor.ts`).
- **Package 7 & Native Simplification (ADR 0018):** Rewrote operations runbook (`docs/runbook.md`); intentionally shelved Docker configurations in favor of native Python + Node runtimes per mentor/intern decision.
- **Package 8 (Testing Depth):** Added concurrency, fuzzing, rate-limit `429`, and DB failover `503` tests (`backend/tests/test_testing_depth.py`), shared 10-class UI formatter (`frontend/src/utils/diseaseMetadata.ts`), and zero-dependency Node 24 frontend unit tests (`frontend/tests/frontend.test.ts`).
- **Package 9 (Trust, Legal & Agricultural Safety):** Authored `docs/PRIVACY_POLICY.md` and `docs/TERMS_AND_DISCLAIMER.md`; added 10-class scope, zero-storage pledge, Lab-to-Farm Domain Gap honesty, and agronomist disclaimer to `About.tsx` and app footer.
- **Package 10 (Release Candidate Audit):** Updated `.env.example`, `README.md`, `docs/deploy.md`, `docs/RELEASE_CHECKLIST.md`, and `App.tsx` (`v1.0.0 RC1`).

### Pending Before Final `v1.0.0` Tag
- Live deployment to Render (backend) + Vercel (frontend) + Neon PostgreSQL.
- End-to-end smartphone testing on external mobile networks and empirical recording of real farm-photo accuracy.

---

## [0.1.0] - 2026-11-07

### Added
- Phase 0–6 initial prototype foundation (`AGENTS.md`, `.env.example`, FastAPI skeleton, React Vite scaffold, PlantVillage initial split, and ADRs 0001–0009).
