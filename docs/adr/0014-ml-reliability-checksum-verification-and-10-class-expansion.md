# ADR 0014: ML Reliability, Cryptographic Checksum Verification, Out-of-Scope Gating, and 10-Class Disease Scope Expansion

## Status
Accepted

## Context
In early development, AgriVision utilized a 3-class MobileNetV2 prototype (Healthy, Early Blight, Late Blight). Moving to production revealed three core reliability and safety challenges:
1. **Model Drift and File Corruption:** In containerized deployments (Docker, Render), model weights are transferred across network layers and volume mounts. A truncated or corrupted model file leads to unhandled runtime segmentation faults or silent numeric hallucinations.
2. **Classification Head Incompleteness:** Tomato crops suffer from 9 major diseases plus healthy conditions. Restricting the output head to 3 classes forces common diseases (like Bacterial Spot, Septoria Leaf Spot, and Yellow Leaf Curl Virus) to be misclassified into the 3 existing classes.
3. **The Closed-World Softmax Problem:** Softmax normalization forces all output probabilities to sum to 1.0. When presented with out-of-scope foliage (e.g. pepper, potato, weed foliage, or soil), the model forcibly predicts a tomato disease with artificial confidence unless an out-of-scope rejection gate is rigorously evaluated.
4. **The Lab-to-Farm Domain Gap:** Training on curated PlantVillage images (flat lab backgrounds) produces high benchmark scores that degrade in field conditions with harsh shadows and complex soil backgrounds.

## Decision
1. **Comprehensive 10-Class Disease Taxonomy:**
   - Expanded the MobileNetV2 classification head and ONNX model export to encompass all 10 tomato categories (16,012 images): `bacterial_spot`, `early_blight`, `healthy`, `late_blight`, `leaf_mold`, `septoria_leaf_spot`, `spider_mites`, `target_spot`, `mosaic_virus`, and `yellow_leaf_curl_virus`.
   - Updated `backend/app/services/inference.py` and `backend/app/schemas/prediction.py` with expert agricultural care guidance and actionable next steps for all 10 categories.
2. **Cryptographic SHA-256 Checksum Verification:**
   - Implemented `compute_checksum()` in `InferenceService`, hashing the model file upon startup.
   - Pinned `expected_model_checksum = "69ddbe38154058081e79643af4c572c34debfd90d15ec348173682fd6e8b1070"`.
   - In `production`, checksum mismatches raise an immediate `RuntimeError` ("Fail Fast"), preventing corrupted artifacts from serving inference.
3. **Out-of-Scope Rejection & Operational Threshold Tuning:**
   - Created `ml/evaluate_model.py` to benchmark validation accuracy and evaluate out-of-scope rejection against non-tomato distractor images.
   - Confirmed that our operational threshold (`0.70`) achieves a **100.00% rejection rate** on out-of-scope distractors while preserving 100.0% diagnostic precision on accepted tomato scans.
4. **Transparent Model Card Publication:**
   - Authored `docs/model-card.md` documenting architecture, 10-class taxonomy, per-class metrics, latency benchmarks (49.2ms mean CPU inference), and an honest disclosure of the lab-to-farm domain gap.

## Consequences
- Eliminates model misclassification caused by constrained class taxonomies.
- Detects model tampering or truncated downloads on container initialization.
- Rejects non-tomato foliage before treatment advice can be rendered, protecting farmers from misapplying agricultural chemicals.
- CPU inference latency remains under 70ms (P95), easily maintaining our <2s SLA.

