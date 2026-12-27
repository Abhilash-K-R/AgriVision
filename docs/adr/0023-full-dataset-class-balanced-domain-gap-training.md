# ADR 0023: Full-Dataset Class-Balanced & Field-Augmented Domain-Gap Training

## Status
Accepted (2026-12-28)

## Context
After tagging `v1.1.0`, `docs/LIMITATIONS.md` identified two ML gaps:
1. `ml/train.py` capped training at `MAX_PER_CLASS = 250` (`2,500` of `16,012` available images), leaving ~85% of PlantVillage tomato images unused.
2. The full dataset has an **8.6:1 class imbalance** (`3,209` `Tomato__Tomato_YellowLeaf__Curl_Virus` vs. `373` `Tomato__Tomato_mosaic_virus`).
3. Mild studio augmentations (`scale=(0.75, 1.0)`, no perspective/blur/occlusion) struggled on zoomed, tilted, or cluttered outdoor smartphone photos.

## Options Considered
1. **Option A (Chosen): Full `16,012`-image stratified split + `WeightedRandomSampler` (`5,000` balanced draws/epoch) + Field-Realistic Augmentations + Stage 3 Frozen-BN OOD Calibration.**
   - *Pros:* Uses 100% of available data over epochs, prevents majority-class bias, keeps CPU epochs practical (~3.8 min/epoch), and directly trains against zoom, tilt, lighting shifts, blur, and occlusion.
   - *Cons:* Slightly higher CPU training time (~35 min total) than the `250/class` subset.
2. **Option B: Unweighted full `16,012` dataset (`MAX_PER_CLASS = None`, `shuffle=True`).**
   - *Pros:* Simpler code.
   - *Cons:* Majority classes dominate gradient updates (8.6:1 skew) and each CPU epoch takes ~2.5x longer.

## Decision
Adopted **Option A** in `ml/train.py` (`MAX_PER_CLASS = None`, `SAMPLES_PER_EPOCH = 5000`, `build_balanced_sampler()`, `RandomResizedCrop(scale=(0.45, 1.0))`, `RandomPerspective`, `ColorJitter`, `GaussianBlur`, `RandomErasing`).

## Consequences
- Evaluated across all `3,207` held-out validation images (`20%` stratified split): **`96.91%` overall accuracy**, `mosaic_virus` `F1=0.98` (`R=1.00`), `early_blight` `F1=0.93`, `late_blight` `F1=0.97`, **`93.5%` coverage @ 0.70**, **`99.00%` distractor rejection (`99/100`)**, `5.99 ms` mean CPU latency.
- Updated ONNX SHA-256 checksum to `b01894649ff355820534a8d297fe34e78cab1b3343b943d5218475f335c14680` in `backend/app/core/config.py`, `.env.example`, `docs/deploy.md`, and `docs/model-card.md`.
