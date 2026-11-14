# AgriVision: Data Scoping & Preservation Manifest

**Date:** 2026-11-14  
**Scope Decision:** Comprehensive Tomato-Only Coverage (All 10 PlantVillage Tomato Classes Preserved)

---

## 1. Verified Target Tomato Classes (100% INTACT & PRESERVED)

All 10 tomato categories are permanently retained to provide farmers with complete diagnostic coverage across all major tomato pathogens:

| Class Index | Class Folder Name | Pathogen / Condition | Verified File Count | Preservation Status |
|---|---|---|---|---|
| **0** | `Tomato_healthy` | Reference healthy tomato foliage | **1,591** images | **PRESERVED** |
| **1** | `Tomato_Early_blight` | *Alternaria solani* (Fungal) | **1,000** images | **PRESERVED** |
| **2** | `Tomato_Late_blight` | *Phytophthora infestans* (Oomycete) | **1,909** images | **PRESERVED** |
| **3** | `Tomato_Bacterial_spot` | *Xanthomonas* spp. (Bacterial) | **2,127** images | **PRESERVED** |
| **4** | `Tomato_Leaf_Mold` | *Passalora fulva* (Fungal) | **952** images | **PRESERVED** |
| **5** | `Tomato_Septoria_leaf_spot` | *Septoria lycopersici* (Fungal) | **1,771** images | **PRESERVED** |
| **6** | `Tomato_Spider_mites_Two_spotted_spider_mite` | *Tetranychus urticae* (Pest/Acarid) | **1,676** images | **PRESERVED** |
| **7** | `Tomato__Target_Spot` | *Corynespora casiicola* (Fungal) | **1,404** images | **PRESERVED** |
| **8** | `Tomato__Tomato_mosaic_virus` | Tobamovirus (Viral) | **373** images | **PRESERVED** |
| **9** | `Tomato__Tomato_YellowLeaf__Curl_Virus` | Begomovirus (Viral) | **3,209** images | **PRESERVED** |
| **TOTAL** | **Comprehensive Tomato Corpus** | **All 10 Tomato Conditions** | **16,012 images** | **100% PRESERVED** |

---

## 2. Removed Non-Tomato Datasets & Redundant Archives

| Category / Directory | What it was | Status | Reason |
|---|---|---|---|
| `Pepper__bell___*` | Bell pepper leaves (Bacterial spot & Healthy) | Deleted by user | Non-tomato crop; out of scope. |
| `Potato___*` | Potato leaves (Early blight, Late blight, Healthy) | Deleted by user | Non-tomato crop; out of scope. |
| `PlantVillage/PlantVillage` (nested) | Accidental nested clone of tomato folders | Earmarked for cleanup | 100% redundant clone from unzipping. |
| `train_val_test` (legacy multi-crop split) | Pre-split directory containing old pepper/potato splits | Earmarked for cleanup | Will be regenerated cleanly with all 10 tomato classes. |
