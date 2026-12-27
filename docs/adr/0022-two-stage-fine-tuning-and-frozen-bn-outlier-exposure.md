# ADR 0022: Two-Stage Fine-Tuning, Frozen-BN Outlier Exposure, and Inconclusive Triage UX

## Status
Accepted

## Context
During live browser verification on `http://localhost:5173`, uploading a real PlantVillage single-leaf image scored only `15%` confidence and triggered an out-of-scope rejection (`"Not a Tomato Plant"`). Inspecting `ml/metrics.json` revealed the root cause: while argmax accuracy on 400 validation samples was `81.50%`, **only `4.75%` of genuine tomato leaves crossed the `0.70` confidence threshold (`tomato_coverage = 0.0475`)** because 3 frozen-backbone epochs produced small, flat logits across 10 classes.

Fixing accuracy and coverage introduced two secondary engineering challenges:
1. **Standard fine-tuning without OOD calibration (`features[14:]` unfrozen) dropped synthetic distractor rejection at `0.70` from `100%` to `66%`**, as dark/geometric boxes triggered `late_blight` confidence (`0.71–0.80`).
2. **Naive Outlier Exposure with unfrozen `BatchNorm2d` poisoned running statistics** (`Val Acc` dropped from `97.0%` to `56.4%` in 1 epoch because OOD textures corrupted BatchNorm `running_mean`/`running_var`).

## Decisions

### 1. Three-Stage Stratified Transfer Learning Pipeline (`ml/train.py`)
- **Stratified Split (`get_balanced_samples_and_splits`):** Deterministic `80/20` split (`seed=42`) across `250` images per class (`2,000` train / `500` held-out validation across all 10 classes), imported directly by `ml/evaluate_model.py` so training and evaluation splits never diverge.
- **Stage 1 (3 epochs, frozen features, `lr=5e-3`) + Stage 2 (5 epochs, unfreeze `features[14:]`, `CosineAnnealingLR`):** Reached **`97.00%`** validation accuracy.
- **Stage 3 (Frozen-BN Embedding Outlier Exposure):** Locked `model.features` in `.eval()` mode (preserving true leaf BatchNorm running stats), extracted cached `1280-D` embeddings (`2,000` train + `500` val + `800` independent `seed=999` synthetic non-leaf textures), and calibrated `model.classifier` using `CrossEntropyLoss + 1.2 * KL(log_softmax(OOD) || Uniform(1/10))`.

### 2. Clarify Inconclusive / Non-Tomato Copy (`router.py`, `ResultCard.tsx`)
Updated rejected copy to distinguish zoomed-out/blurry field shots from non-tomato plants without exceeding `Prediction.rejection_reason` `VARCHAR(200)`:
`"Inconclusive scan (<pct>% vs 70% required). Zoom closely on ONE well-lit tomato leaf; non-tomato plants are rejected."`

## Consequences

### Measured Results (`ml/metrics.json`)
- **Held-out Validation Accuracy (`n=500`):** `81.50%` -> **`95.40%`**
- **Tomato Coverage at `0.70` Threshold:** `4.75%` -> **`87.00%`** (**18× improvement**)
- **Accuracy on Accepted Tomato Scans (`>= 0.70`):** **`99.08%`**
- **Out-of-Scope Rejection Rate (`100` `seed=42` distractors):** **`100.00%`** (`100/100 rejected`)
- **CPU Mean Latency:** **`54.94 ms`** (`P95: 70.83 ms`)
- **Updated SHA-256 Checksum:** `acf09345d6ffc58a57aaac0f0cb2a783ecb76efcac1d7f2f3be5e973cacc594f`

### Trade-offs
- Training requires ~38 minutes on CPU for Stages 1–2 from scratch (`--stage3-only` calibrates in ~2m 16s from `best_model.pth`).
- PlantVillage studio backgrounds remain distinct from cluttered outdoor multi-leaf photos; outdoor multi-leaf shots may still score below `0.70` unless framed closely on one leaf.
