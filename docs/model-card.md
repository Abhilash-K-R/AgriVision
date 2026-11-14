# Model Card: AgriVision Tomato Disease Diagnostic Intelligence (v1.0-tomato10) 🍅

## 1. Overview & Model Details
- **Model Name:** AgriVision MobileNetV2 10-Class Tomato Classifier
- **Model Version:** `v1.0.0-tomato10`
- **Model Artifact:** `ml/models/agrivision_mobilenetv2.onnx`
- **Cryptographic SHA-256 Checksum:** `69ddbe38154058081e79643af4c572c34debfd90d15ec348173682fd6e8b1070`
- **Backbone Architecture:** MobileNetV2 with transfer learning and an embedded `nn.Softmax(dim=1)` activation head
- **Parameters:** ~2.23 Million Parameters (~8.8 MB ONNX serialization)
- **Task:** 10-class multi-category classification of tomato foliage (9 diseases + 1 healthy reference condition)
- **Runtime Target:** CPU execution via ONNX Runtime (<50ms mean latency per request)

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

*Evaluated on 400 held-out validation images using fixed random seed 42 via `ml/evaluate_model.py`.*

- **Overall Validation Accuracy:** **81.50%**
- **Out-of-Scope Rejection Rate (@ 0.70 Threshold):** **100.00%** (100/100 distractors safely rejected)
- **Mean Inference Latency (CPU):** **49.19 ms** (P95: 68.91 ms, easily meeting the <2s SLA)

### Per-Class Performance Table

| Condition | Precision | Recall | F1-Score | Validation Support |
| :--- | :---: | :---: | :---: | :---: |
| **Bacterial Spot** | 0.81 | 0.84 | 0.83 | 45 |
| **Early Blight** | 0.95 | 0.51 | 0.67 | 39 |
| **Healthy** | 0.90 | 0.98 | 0.93 | 44 |
| **Late Blight** | 0.68 | 0.76 | 0.72 | 34 |
| **Leaf Mold** | 0.91 | 0.81 | 0.85 | 36 |
| **Septoria Leaf Spot** | 0.97 | 0.80 | 0.88 | 40 |
| **Spider Mites** | 0.64 | 0.95 | 0.76 | 41 |
| **Target Spot** | 0.68 | 0.73 | 0.70 | 44 |
| **Mosaic Virus** | 0.95 | 0.90 | 0.92 | 39 |
| **Yellow Leaf Curl Virus** | 0.89 | 0.84 | 0.86 | 38 |

---

## 4. Confidence Threshold Tuning & Out-of-Scope Gating

Because Softmax heads force class probabilities to sum to 1.0, non-tomato images (pepper, potato, weeds, backgrounds) produce artificial confidence unless bounded. We evaluated threshold trade-offs on validation data:

| Threshold | Precision / Accuracy on Accepted | Rejection of Non-Tomato Distractors | Operational Recommendation |
| :---: | :---: | :---: | :--- |
| `0.50` | 98.9% | 100.0% | Allows higher false positives in degraded lighting. |
| `0.60` | 97.7% | 100.0% | Moderate safety margin. |
| **`0.70` (Active)** | **100.0%** | **100.0%** | **Optimal balance: 100% out-of-scope rejection while protecting diagnostic precision.** |
| `0.80` | 100.0% | 100.0% | Overly conservative; rejects valid field scans with minor shadows. |

---

## 5. Critical Limitations & The "Lab-to-Farm" Domain Gap

1. **Curated Lab Backgrounds:**
   - PlantVillage photographs were captured in controlled university settings with flat gray/black backdrops and uniform artificial illumination.
   - Real-world farm photographs captured via mobile phones introduce soil textures, sunlight glares, morning dew drops, and leaf motion blur. Under such conditions, prediction confidence will naturally decrease.
2. **Strict Tomato Focus:**
   - AgriVision is specialized solely for tomato plants. Uploading non-tomato foliage is designed to fail the 0.70 confidence threshold and trigger the out-of-scope triage warning: *"Not recognized as a tomato plant. AgriVision exclusively analyzes tomato plants."*
3. **Decision Support, Not Chemical Authority:**
   - AgriVision provides actionable advisory next steps to assist early intervention. It does not replace on-site consultation with certified agricultural extension agents or certified agronomists.
