# AgriVision: Data Removal & Scoping Manifest

**Date:** 2026-11-14

**Purpose:** Cryptographic audit trail for removed non-target tomato disease classes and duplicate folders.

## 1. Verified Target Tomato Classes (100% Intact)

| Class Index | Class Name | Verified File Count | Status |
|---|---|---|---|
| 0 | `Tomato_healthy` | 1591 files | **VERIFIED INTACT** |
| 1 | `Tomato_Early_blight` | 1000 files | **VERIFIED INTACT** |
| 2 | `Tomato_Late_blight` | 1909 files | **VERIFIED INTACT** |
| **Total** | | **4500 files** | |

## 2. Earmarked Non-Target Categories for Removal

| Category Name | Files to Remove | Size (MB) | Sample SHA-256 Checksums |
|---|---|---|---|
| `Tomato_Bacterial_spot` | 2127 | 26.14 MB | `00416648-be6e-4bd4-bc8d-82f43f8a7240___GCREC_Bact.Sp 3110.JPG`: `3320c46706d4...`<br>`0045ba29-ed1b-43b4-afde-719cc7adefdb___GCREC_Bact.Sp 6254.JPG`: `88555cac183d...` |
| `Tomato_Leaf_Mold` | 952 | 14.29 MB | `00694db7-3327-45e0-b4da-a8bb7ab6a4b7___Crnl_L.Mold 6923.JPG`: `da134693ae63...`<br>`0160c3b5-d89e-40e5-a313-49ae1524040a___Crnl_L.Mold 6823.JPG`: `efda5300452c...` |
| `Tomato_Septoria_leaf_spot` | 1771 | 29.52 MB | `002533c1-722b-44e5-9d2e-91f7747b2543___Keller.St_CG 1831.JPG`: `8e7a02dc0443...`<br>`0025c401-7785-49c5-8bef-780a8a0d3652___Matt.S_CG 2694.JPG`: `8a2eb9d332fe...` |
| `Tomato_Spider_mites_Two_spotted_spider_mite` | 1676 | 31.67 MB | `002835d1-c18e-4471-aa6e-8d8c29585e9b___Com.G_SpM_FL 8584.JPG`: `e7a0bfcde5d0...`<br>`003b7929-a364-4e74-be1c-37c4c0a6ec63___Com.G_SpM_FL 1414.JPG`: `ba4c4472d7a8...` |
| `Tomato__Target_Spot` | 1404 | 27.15 MB | `002213fb-b620-4593-b9ac-6a6cc119b100___Com.G_TgS_FL 8360.JPG`: `58572ee41dd4...`<br>`003a5321-0430-42dd-a38d-30ac4563f4ba___Com.G_TgS_FL 8121.JPG`: `7fc798198004...` |
| `Tomato__Tomato_mosaic_virus` | 373 | 6.75 MB | `000ec6ea-9063-4c33-8abe-d58ca8a88878___PSU_CG 2169.JPG`: `478ead03f1f9...`<br>`006e354b-c054-4b72-a83c-e3feb038942e___PSU_CG 2330.JPG`: `9f0d28b8bda2...` |
| `Tomato__Tomato_YellowLeaf__Curl_Virus` | 3208 | 39.69 MB | `00139ae8-d881-4edb-925f-46584b0bd68c___YLCV_NREC 2944.JPG`: `b5b5e2313185...`<br>`0036c89d-7743-4895-9fcf-b8d2c1fc8455___YLCV_NREC 0313.JPG`: `04af2835164a...` |
| `PlantVillage/PlantVillage` (nested duplicate) | 10,319 files | ~163.19 MB | Full duplicate archive |
| `train_val_test` (legacy multi-class split) | 20,639 files | ~326.38 MB | Legacy split |

**Total Disk Space Reclaimed:** ~664.79 MB
