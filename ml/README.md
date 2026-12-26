# Machine Learning Pipeline & Dataset Documentation

## 1. Dataset Overview
- **Name:** PlantVillage Tomato Disease Subset
- **Origin / Source:** [PlantVillage Open Dataset (Hughes & Salathé, 2015)](https://github.com/spMohanty/PlantVillage-Dataset)
- **License:** Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0)
- **Target Crop:** Solanum lycopersicum (Tomato)
- **Target Classes for v1:**
  1. `Tomato_Early_blight` (Fungal pathogen: *Alternaria solani*) — 1,000 images
  2. `Tomato_Late_blight` (Oomycete pathogen: *Phytophthora infestans*) — 1,909 images
  3. `Tomato_healthy` (Healthy reference foliage) — 1,591 images
  - **Total Target Corpus:** 4,500 images
- **Download Date:** 2026-11-07
- **Out-of-Scope Rejection Suite:** 300 non-tomato leaf images (150 pepper, 150 potato) in `ml/data/out_of_scope_eval/` for OOD validation.

## 2. Leak-Free Partitioning Strategy
- **Seed:** Fixed deterministic seed `42` across Python, NumPy, and PyTorch.
- **Split Ratio:**
  - **Training:** 70%
  - **Validation:** 15%
  - **Holdout Test:** 15%
- **Leak-Free Guarantee:** Image partitioning occurs at the raw file directory level *prior* to applying any data augmentation (rotations, flips, crops) or pixel normalization. This ensures that augmented variants of test images never enter the training set.

## 3. Model Architecture & Export
- **Base Network:** MobileNetV2 pre-trained on ImageNet.
- **Classification Head:** Linear classifier mapping 1280 feature dimensions to 3 disease classes.
- **Inference Runtime:** Exported to Open Neural Network Exchange (`.onnx`) format with dynamic batch dimensions `[batch_size, 3, 224, 224]`.
- **Runtime Engine:** ONNX Runtime (CPU execution provider) inside FastAPI.

## 4. Reproducing Results
1. Prepare splits:
   ```bash
   python ml/data_prep.py
   ```
2. Train model:
   ```bash
   python ml/train.py
   ```
3. Export ONNX graph:
   ```bash
   python ml/export_onnx.py
   ```

