# AgriVision Terms of Use & Agricultural Safety Disclaimer

**Last Updated:** December 2026  
**Target Crop Scope:** Tomato (*Solanum lycopersicum*) foliage only

---

## 1. Educational & Decision-Support Tool Only

AgriVision provides automated computer vision screening and general plant care guidance to assist growers in spotting potential leaf stress early.

> **IMPORTANT DISCLAIMER:** AgriVision is **not** a substitute for a licensed agronomist, certified crop advisor, laboratory assay, or local agricultural extension service. Predictions and suggested treatments are advisory only. Do not apply restricted pesticides, copper sprays, or commercial fungicides solely based on an automated confidence score without confirming field symptoms and following local regulatory dosage guidelines.

---

## 2. Strict Tomato-Only Operational Scope

AgriVision's neural network is trained solely across **10 tomato foliage conditions** (9 disease/pest conditions plus healthy reference foliage):
1. Healthy
2. Bacterial Spot
3. Early Blight
4. Late Blight
5. Leaf Mold
6. Septoria Leaf Spot
7. Spider Mites
8. Target Spot
9. Mosaic Virus
10. Yellow Leaf Curl Virus

Non-tomato crops (such as potato, pepper, corn, or weeds) and ambiguous captures scoring below our **70% (`0.70`) confidence threshold** are intentionally rejected with an out-of-scope notice.

---

## 3. Known Limitations ("Lab-to-Farm" Domain Gap)

Users are explicitly informed that:
- The underlying MobileNetV2 model was trained on the **PlantVillage** dataset, where individual leaves are photographed against controlled lab backgrounds under even lighting.
- Real smartphone photographs taken outdoors feature soil, shadows, water droplets, overlapping stems, and motion blur. Real-world field accuracy is typically lower than lab validation accuracy (95.40% on held-out single-leaf studio validation images), which is why every prediction includes an explicit confidence gauge and human verification prompt.

---

## 4. Limitation of Liability

To the maximum extent permitted by law, AgriVision and its contributors provide the software **"AS IS"** without warranties of merchantability, fitness for an agricultural yield guarantee, or uninterrupted cloud availability. Growers remain solely responsible for crop management decisions and chemical safety precautions.
