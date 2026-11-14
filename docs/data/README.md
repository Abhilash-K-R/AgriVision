# AgriVision Dataset Provenance & Data Architecture

## 1. Provenance & Attribution
- **Dataset Name:** PlantVillage Tomato Disease Benchmark (Hughes & Salathé, 2015)
- **Source Repository:** [spMohanty/PlantVillage-Dataset](https://github.com/spMohanty/PlantVillage-Dataset)
- **License:** Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0)
- **Target Plant:** *Solanum lycopersicum* (Tomato)
- **Download Date:** 2026-11-07

---

## 2. In-Scope Disease Classes (AgriVision v1)
AgriVision v1 is strictly scoped to three classes:

| Class Index | Folder Name | Pathogen / Condition | Verified Raw Count |
|---|---|---|---|
| **0** | `Tomato_healthy` | Reference healthy leaf foliage | **1,591** images |
| **1** | `Tomato_Early_blight` | *Alternaria solani* (Fungal) | **1,000** images |
| **2** | `Tomato_Late_blight` | *Phytophthora infestans* (Oomycete) | **1,909** images |
| **Total** | | | **4,500** images |

---

## 3. Out-of-Scope Rejection Evaluation Set
To evaluate the model's confidence threshold (< 0.70) and prevent false diagnoses when non-tomato foliage is presented, a quarantined evaluation set is maintained:
- **Location:** `ml/data/out_of_scope_eval/`
- **Total Samples:** 300 images (150 *Capsicum annuum* / Pepper, 150 *Solanum tuberosum* / Potato)
- **Isolation Guarantee:** These samples are excluded from all training scripts and only used for Phase 8 Out-of-Distribution (OOD) rejection testing.

---

## 4. Partitioning & Leak-Free Guarantee
- **Split Ratio:** 70% Train, 15% Validation, 15% Holdout Test
- **Fixed Seed:** `42` (applied to Python `random`, NumPy, and PyTorch)
- **Leak-Free Protocol:** Splitting is performed strictly at the raw file directory level *prior* to any image transformations, normalizations, or augmentations. This guarantees zero data contamination between training and test sets.

