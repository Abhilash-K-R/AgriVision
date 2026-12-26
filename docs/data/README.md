# AgriVision Dataset Provenance & Data Architecture

## 1. Provenance & Attribution
- **Dataset Name:** PlantVillage Tomato Disease Benchmark (Hughes & Salathé, 2015)
- **Source Repository:** [spMohanty/PlantVillage-Dataset](https://github.com/spMohanty/PlantVillage-Dataset)
- **License:** Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0)
- **Target Plant:** *Solanum lycopersicum* (Tomato)
- **Download Date:** 2026-11-07
- **Corpus Size:** 16,012 verified unique tomato leaf photographs

---

## 2. Comprehensive Tomato Classes (10 Classes)
AgriVision provides full diagnostic coverage across all 10 tomato categories present in PlantVillage:

| Class Index | Class Identifier | Pathogen / Condition | Type | Verified Image Count |
|---|---|---|---|---|
| **0** | `healthy` | Healthy foliage reference | Healthy | **1,591** |
| **1** | `early_blight` | *Alternaria solani* | Fungal | **1,000** |
| **2** | `late_blight` | *Phytophthora infestans* | Oomycete | **1,909** |
| **3** | `bacterial_spot` | *Xanthomonas* species | Bacterial | **2,127** |
| **4** | `leaf_mold` | *Passalora fulva* | Fungal | **952** |
| **5** | `septoria_leaf_spot` | *Septoria lycopersici* | Fungal | **1,771** |
| **6** | `spider_mites` | *Tetranychus urticae* | Pest / Acarid | **1,676** |
| **7** | `target_spot` | *Corynespora casiicola* | Fungal | **1,404** |
| **8** | `mosaic_virus` | Tomato Mosaic Tobamovirus | Viral | **373** |
| **9** | `yellow_leaf_curl_virus`| Tomato Yellow Leaf Curl Begomovirus | Viral | **3,209** |
| **TOTAL** | | | | **16,012 images** |

---

## 3. Partitioning & Leak-Free Protocol
- **Split Strategy:** 70% Training, 15% Validation, 15% Holdout Test
- **Fixed Deterministic Seed:** `42`
- **Leak-Free Guarantee:** Directory-level file partitioning executed before any image augmentation or normalization transforms.
