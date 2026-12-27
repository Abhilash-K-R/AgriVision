# AgriVision Known Limitations & Failure Modes

This document records the known technical, operational, and machine-learning failure modes of AgriVision (`v1.0.0-rc1`) across all layers, alongside the current safety mitigations and planned v2 improvements.

> For ML benchmark metrics and threshold tuning details, see [`docs/model-card.md`](model-card.md).  
> For operational incident troubleshooting, see [`docs/runbook.md`](runbook.md).

---

## 1. Machine Learning & Computer Vision Limitations

| Limitation / Failure Mode | Root Cause in Codebase | Observed Impact | Mitigation / Future Fix |
|---|---|---|---|
| **Lab-to-Farm Domain Gap** | Trained on PlantVillage (`ml/train.py`), where single detached leaves lie flat on clean studio gray/black backdrops. | Cluttered field photos (soil, stems, glare, dew, multiple leaves) reduce confidence or confuse lesions (e.g., an iStock outdoor *Early Blight* leaf predicted *Late Blight* at `80%`). | `0.70` safety rejection threshold, clear zoom-on-one-leaf prompt (`router.py`), `Yes/No` feedback loop, and outdoor dataset collection in v2. |
| **Dual-Infection Blindness** | Single-label `Softmax(dim=1)` classifier (`ml/export_onnx.py`) assigns probabilities summing to `1.0` across 10 mutually exclusive classes. | A single leaf infected simultaneously by two conditions (e.g., *Spider Mites* + *Early Blight*) cannot output multi-label predictions. | Multi-label sigmoid classification head planned for v2. |
| **Related Crop Lookalikes** | Out-of-scope rejection (`100.00%` in `ml/metrics.json`) was evaluated on synthetic non-leaf distractors, not live non-tomato *Solanaceae* leaves (potato, pepper, eggplant). | Green leaves from related species share chlorophyll/blight textures and could score `>= 0.70` without a negative crop class. | Add real non-tomato crop foliage samples (potato, pepper, weeds) as an explicit negative/OOD class in v2. |
| **Non-Disease Plant Stress** | Classes cover 9 specific pathogens/pests plus `healthy` (`backend/app/schemas/prediction.py`). | Nutrient deficiencies (N/Mg chlorosis), herbicide burn, or physical insect chewing map unpredictably or fall below `0.70` (`Inconclusive`). | Disclosed via decision-support disclaimer (`TERMS_AND_DISCLAIMER.md`). |
| **CPU Subset Training Cap** | `ml/train.py` caps training to `250` images per class (`2,500` total out of `16,012` images) for CPU training efficiency. | Leaves ~13,500 PlantVillage samples unused; borderline `Early Blight` vs. `Target Spot` single leaves (`~13%` of val) score below `0.70`. | Full-dataset GPU training run planned for v2. |

---

## 2. Backend & Infrastructure Limitations

| Limitation / Failure Mode | Root Cause in Codebase | Observed Impact | Mitigation / Future Fix |
|---|---|---|---|
| **Free-Tier Cold Starts** | Render free tier sleeps idle Python processes after ~15 minutes. | First request after sleep incurs `30–60s` startup delay (loading ONNX weights, SHA-256 check, pre-warming, waking Neon). `<2s` SLA applies only when **warm**. | Frontend loading banner (`LoadingSpinner.tsx`) warns users gracefully during cold wakes. |
| **Shared Rural IP Rate Collisions** | `limiter` (`backend/app/core/rate_limit.py`) tracks `/predict` (`5/minute`) via `get_remote_address` IP. | Farmers behind a shared carrier CGNAT IP or community Wi-Fi can hit `429 Too Many Requests` collectively within 60 seconds. | Move from IP-only rate limiting to per-device/session token buckets in Redis when auth is added. |
| **Global Anonymous History** | `GET /api/v1/history` returns paginated rows from shared `predictions` table (`router.py`) because v1 excludes user accounts. | Any visitor browsing History sees anonymized scans from recent users globally. | Zero photos, zero GPS/EXIF, and zero PII are saved (`PRIVACY_POLICY.md`); add user accounts or browser-local session filtering in v2. |
| **Single-Worker In-Memory State** | `MetricsCollector` (`backend/app/core/metrics.py`) and SlowAPI memory store reside in worker RAM. | Counters reset on restart; multi-worker deployments (`WEB_CONCURRENCY > 1`) fragment rate limits and metrics per process. | Externalize counters and rate limits to Redis for multi-worker scaling. |
| **No Automated Retention Cron** | `purge_old_records()` (`backend/app/db/retention.py`) executes cascading 90-day cleanup on demand, without a scheduled daemon inside FastAPI. | Rows older than 90 days persist until a scheduled job invokes `purge_old_records()`. | Configure a nightly Render Cron Job or GitHub Actions schedule after production launch. |

---

## 3. Frontend & Mobile Field Limitations

| Limitation / Failure Mode | Root Cause in Codebase | Observed Impact | Mitigation / Future Fix |
|---|---|---|---|
| **5 MB Guard Runs Before Compression** | `CameraCapture.tsx` (`handleFileChange`) checks `file.size > 5MB` *before* `api.predict()` runs `<canvas>` compression (`imageCompressor.ts`). | Uncompressed `8–12 MB` smartphone photos are rejected immediately in the UI before the compressor can shrink them to `~150 KB`. | Run `compressImageForUpload()` immediately on file selection in `handleFileChange` prior to checking `5 MB`. |
| **No Offline ML Inference** | ONNX Runtime runs server-side in FastAPI (`backend/app/services/inference.py`), not browser WebAssembly (`onnxruntime-web`). | Completely offline farms without mobile data cannot run `/predict` (PWA caches only UI shell). | Client-side WASM inference fallback planned for future offline builds. |
| **Pre-Cloud Release Candidate** | Live Render, Vercel, Neon DB, and a 100-photo physical smartphone outdoor trial remain pending (`docs/RELEASE_CHECKLIST.md`). | Verified locally (`42/42` backend tests, `6/6` frontend tests, green GitHub CI) as **`v1.0.0-rc1`**, awaiting cloud verification before tagging `v1.0.0`. | Execute Part B of `docs/RELEASE_CHECKLIST.md`. |
