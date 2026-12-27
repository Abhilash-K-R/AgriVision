# AgriVision `v1.0.0` Release Readiness Checklist

This checklist strictly distinguishes **verified engineering gates** from **live production steps** that require cloud credentials and physical field hardware.

---

## Part A: Verified Locally (Engineering & Quality Gates)

- [x] **Branch Hygiene:** All development completed on scoped feature branches merged to `dev` (zero direct commits to `main`).
- [x] **Backend Static Analysis:** `ruff check backend/`, `ruff format --check backend/`, and `mypy --config-file backend/pyproject.toml backend/app` pass with zero errors.
- [x] **Backend Automated Tests & Coverage:** `pytest backend/tests` passes (**42/42 tests**, **92.94% coverage** vs. 60% minimum gate), covering happy paths, security/EXIF/magic-bytes, DB pooling/retention, ML checksums, observability, `<2s` SLA performance, concurrency, rate-limiting, and `production` `503` failover.
- [x] **Frontend Automated Tests & Build:** `npm test` (`6/6` Node 24 native unit tests), `npm run lint` (`ESLint` clean), `npm run typecheck` (`tsc --noEmit` clean), and `npm run build` (`vite build`) pass cleanly.
- [x] **ML Scope & Safety:** 10 tomato categories verified (`ml/evaluate_model.py`: `95.40%` held-out validation accuracy across 500 stratified images, `87.00%` tomato coverage and `99.08%` accepted accuracy at `0.70`, `100.00%` distractor rejection, `54.94ms` mean CPU latency, SHA-256 verified).
- [x] **Security & Privacy Alignment:** Magic-byte MIME checks, 16MP bounds, EXIF/GPS stripping, rate limits (`5/min`, `20/min`, `30/min`), OWASP headers, `.env.example` contract up to date.
- [x] **Trust & Legal Documentation:** `docs/PRIVACY_POLICY.md`, `docs/TERMS_AND_DISCLAIMER.md`, `docs/data-retention.md`, `docs/model-card.md`, `docs/runbook.md`, and `docs/adr/0001`–`0021` complete.

---

## Part B: Manual Actions Required to Ship Live `v1.0.0`

Under engineering honesty rules, AgriVision stays **`v1.0.0-rc1`** until you complete these live external steps:

1. **Merge `dev` into `main` & Push to GitHub:**
   - Open and review Pull Request `dev -> main` on GitHub so GitHub Actions CI executes remotely.
   - Verify CI passes cleanly on `main`.
2. **Provision Managed Infrastructure (per [`docs/deploy.md`](deploy.md)):**
   - Create Neon PostgreSQL database and run `alembic -c backend/alembic.ini upgrade head`.
   - Deploy Render Native Python Web Service (`uvicorn backend.main:app --host 0.0.0.0 --port $PORT`) with `ENVIRONMENT=production` and verified env vars.
   - Deploy Vercel Frontend (`frontend/`, setting `VITE_API_URL` to your Render HTTPS URL) and add that Vercel URL to Render's `CORS_ORIGINS`.
3. **Live Network & Physical Device Verification:**
   - Confirm `GET https://<render-url>/api/v1/health` reports `status: "healthy"`, `model_loaded: true`, `pre_warmed: true`, and `database_connected: true`.
   - Open the Vercel URL on a real smartphone over cellular data (off Wi-Fi), capture tomato leaf photos + a non-tomato object, verify `<2s` warm diagnosis, check `/history` persistence, and submit feedback.
4. **Field Accuracy Benchmark & Final Tag:**
   - Evaluate predictions on a small batch of real outdoor tomato photos and append true real-world metrics honestly to [`docs/model-card.md`](model-card.md).
   - Update `App.tsx` badge from `v1.0.0 RC1` to `v1.0.0` and create Git tag `git tag v1.0.0`.
