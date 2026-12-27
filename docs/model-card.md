# Model Card: AgriVision Tomato Disease Diagnostic Intelligence (v1.0-tomato10) 🍅

> For system-wide infrastructure, frontend, and operational failure modes, see [`docs/LIMITATIONS.md`](LIMITATIONS.md).

## 1. Overview & Model Details
- **Model Name:** AgriVision MobileNetV2 10-Class Tomato Classifier (Calibrated Two-Stage + Frozen-BN Outlier Exposure)
- **Model Version:** `v1.0.0-tomato10`
- **Model Artifact:** `ml/models/agrivision_mobilenetv2.onnx`
- **Cryptographic SHA-256 Checksum:** `acf09345d6ffc58a57aaac0f0cb2a783ecb76efcac1d7f2f3be5e973cacc594f`
- **Backbone Architecture:** MobileNetV2 (`features[14:]` fine-tuned + `nn.Softmax(dim=1)` activation head)
- **Parameters:** ~2.23 Million Parameters (~8.8 MB ONNX serialization)
- **Task:** 10-class multi-category classification of tomato foliage (9 diseases + 1 healthy reference condition)
- **Runtime Target:** CPU execution via ONNX Runtime (`54.94 ms` mean latency per request)

---

## 2. Target Taxonomy & Class Mapping

The model evaluates tomato foliage across 10 distinct health states matching standard agricultural pathology:

| Index | Model Class Key | PlantVillage Source Folder | Condition Type |
| :---: | :--- | :--- | :--- |
| `0` | `bacterial_spot` | `Tomato_Bacterial_spot` | Bacterial Infection (*Xanthomonas*) |
| `1` | `early_blight` | `Tomato_Early_blight` | Fungal Infection (*Alternaria solani*) |
| `2` | `healthy` | `Tomato_healthy` | Healthy Reference Foliage |
| `3` | `late_blight` | `Tomato_Late_blight` | Oomycete Pathogen (*Phytophthora infestans*) |
| `4` | `leaf_mold` | `Tomato_Leaf_Mold` | Fungal Infection (*Passalora fulva*) |
| `5` | `septoria_leaf_spot` | `Tomato_Septoria_leaf_spot` | Fungal Infection (*Septoria lycopersici*) |
| `6` | `spider_mites` | `Tomato_Spider_mites_Two_spotted_spider_mite` | Arthropod Pest Infestation (*Tetranychus urticae*) |
| `7` | `target_spot` | `Tomato__Target_Spot` | Fungal Infection (*Corynespora cassiicola*) |
| `8` | `mosaic_virus` | `Tomato__Tomato_mosaic_virus` | Viral Infection (*Tomato Mosaic Tobamovirus*) |
| `9` | `yellow_leaf_curl_virus` | `Tomato__Tomato_YellowLeaf__Curl_Virus` | Viral Infection (*Begomovirus* transmitted by whitefly) |

---

## 3. Quantitative Evaluation Benchmarks

*Evaluated on 500 stratified held-out validation images (50 per class) using fixed random seed 42 via `ml/evaluate_model.py`.*

- **Overall Validation Accuracy:** **95.40%**
- **Tomato Leaf Coverage (@ 0.70 Threshold):** **87.00%** (**99.08%** accuracy on accepted tomato leaves)
- **Out-of-Scope Rejection Rate (@ 0.70 Threshold):** **100.00%** (100/100 synthetic non-leaf distractors safely rejected)
- **Mean Inference Latency (CPU):** **54.94 ms** (P95: **70.83 ms**, easily meeting the <2s SLA)

### Per-Class Performance Table

| Condition | Precision | Recall | F1-Score | Validation Support |
| :--- | :---: | :---: | :---: | :---: |
| **Bacterial Spot** | 0.96 | 0.96 | 0.96 | 50 |
| **Early Blight** | 0.94 | 0.90 | 0.92 | 50 |
| **Healthy** | 0.94 | 1.00 | 0.97 | 50 |
| **Late Blight** | 0.92 | 0.94 | 0.93 | 50 |
| **Leaf Mold** | 1.00 | 0.90 | 0.95 | 50 |
| **Septoria Leaf Spot** | 0.89 | 1.00 | 0.94 | 50 |
| **Spider Mites** | 0.98 | 0.98 | 0.98 | 50 |
| **Target Spot** | 0.94 | 0.92 | 0.93 | 50 |
| **Mosaic Virus** | 0.98 | 1.00 | 0.99 | 50 |
| **Yellow Leaf Curl Virus** | 1.00 | 0.94 | 0.97 | 50 |

---

## 4. Confidence Threshold Tuning & Out-of-Scope Gating

Because Softmax heads force class probabilities to sum to 1.0, Stage 3 training incorporates Frozen-BN Outlier Exposure against synthetic non-leaf textures so out-of-distribution patterns stay uniform while true tomato leaves cross the confidence gate:

| Threshold | Accuracy on Accepted Tomatoes | Tomato Coverage (Accepted %) | Rejection of Non-Tomato Distractors | Operational Recommendation |
| :---: | :---: | :---: | :---: | :--- |
| `0.50` | 97.72% | 96.60% | 100.0% | Higher false-positive tolerance in poor lighting. |
| `0.60` | 98.91% | 91.40% | 100.0% | Moderate safety margin. |
| **`0.70` (Active)** | **99.08%** | **87.00%** | **100.0%** | **Optimal balance: 99.1% accepted tomato accuracy, 87% coverage, and 100% distractor rejection.** |
| `0.80` | 99.75% | 81.20% | 100.0% | Conservative; rejects mild ambiguous leaf angles. |

---

## 5. Critical Limitations & The "Lab-to-Farm" Domain Gap

1. **Curated Lab Backgrounds:**
   - PlantVillage photographs were captured in controlled settings with flat gray/black backdrops and uniform lighting on single detached leaves.
   - Real-world farm photographs with multiple overlapping leaves, stems, soil textures, sunlight glares, or motion blur naturally lower confidence below `0.70` (and are safely marked inconclusive).
2. **Strict Tomato Focus:**
   - AgriVision is specialized solely for tomato plants. Uploading non-tomato foliage or ambiguous busy shots below `0.70` triggers the inconclusive/non-tomato safety notice: *"Inconclusive scan — zoom closely on ONE well-lit tomato leaf; non-tomato plants are rejected."*
3. **Decision Support, Not Chemical Authority:**
   - AgriVision provides actionable advisory next steps to assist early intervention. It does not replace on-site consultation with certified agricultural extension agents or certified agronomists.
