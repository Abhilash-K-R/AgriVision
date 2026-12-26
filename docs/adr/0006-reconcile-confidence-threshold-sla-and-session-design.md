# ADR 0006: Reconcile Confidence Threshold, Latency SLA, and Session Design

## Status
Accepted

## Context
During our architecture alignment audit, we identified three discrepancies between documentation and runtime implementation:
1. **Confidence Threshold:** `backend/app/core/config.py` defines `confidence_threshold = 0.70`, whereas `docs/PRD.md` mentioned `< 0.5` and `docs/model-card.md` stated `75%`.
2. **Latency SLA & Cloud Cold Starts:** `docs/PRD.md` specified an unconditional `< 2s` response time, which fails on Render's free tier when an idle instance experiences a 30–60 second cold start.
3. **Session Design & Privacy:** `docs/PRD.md` stated "no user accounts" but required "prediction history for the current session" without defining how sessions are identified or whether images are persisted.

## Decisions

### 1. Unified Confidence Threshold (0.70)
- `backend/app/core/config.py` is established as the single source of truth (`confidence_threshold = 0.70`).
- Predictions where $\max(\text{softmax}) < 0.70$ are rejected with an actionable prompt to retake the photo in better lighting.
- All documentation (`docs/PRD.md`, `docs/PROJECT_PLAN.md`, `docs/model-card.md`) is harmonized to reflect 0.70.
- A future calibration task in Phase 8 will tune this threshold against real farm photos with out-of-distribution negatives.

### 2. Warm Latency SLA with Cold-Start Disclosure
- The API response time SLA is formally defined as **"< 2.0s when warm"** (CPU inference + image preprocessing + JSON serialization).
- Render free-tier cold starts (30–60s after 15 minutes of inactivity) are explicitly documented as an operational trade-off.
- The frontend client provides visual feedback ("Connecting to diagnosis service...") if a request exceeds 2.5 seconds.

### 3. Client-Side Anonymous Sessions & Image Privacy
- Sessions are identified via an anonymous client-side UUID generated in browser `localStorage`.
- To safeguard farmer privacy and reduce storage costs, **raw uploaded images are never stored in the database or filesystem**.
- Only the SHA-256 image content hash (`image_hash`), predicted class, confidence, care advice, and timestamp are persisted in PostgreSQL.

## Consequences
- **Positive:** Eliminates architectural drift, sets honest expectations for evaluators and interviewers, and protects user privacy.
- **Negative:** Softmax thresholding remains a heuristic that can be fooled by high-confidence out-of-distribution inputs (e.g. non-leaf objects); real field data is required for advanced anomaly detection in v2.

