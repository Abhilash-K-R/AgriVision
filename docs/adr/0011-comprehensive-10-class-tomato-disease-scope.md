# ADR 0011: Expand Scope to Comprehensive 10-Class Tomato Disease Coverage

## Status
Accepted

## Context
In early prototyping (ADR 0002), AgriVision scoped its initial classification to 3 classes (`Healthy`, `Early Blight`, `Late Blight`) to validate the end-to-end stack from model training to inference.

However, in real-world agricultural operations, a tomato farmer's crop can be infected by a wider array of common pathogens, including Bacterial Spot, Leaf Mold, Septoria Leaf Spot, Spider Mites, Target Spot, Mosaic Virus, and Yellow Leaf Curl Virus. Restricting a production model to only 3 classes forces the neural network to misclassify other tomato diseases into Early Blight or Late Blight, which could lead farmers to apply incorrect and ineffective chemical treatments.

The user explicitly clarified that AgriVision is strictly a **tomato-only** product, but must cover **all tomato diseases** present in the benchmark dataset so that tomato farmers have a complete, practical diagnostic tool.

## Decision
1. **Retain All 10 Tomato Categories:**
   Permanently retain all 10 tomato classes (1 healthy reference + 9 disease categories), totaling 16,012 images.
2. **Re-train Classification Head for 10 Classes:**
   Update `ml/train.py` and export `ml/models/agrivision_mobilenetv2.onnx` with output dimension `[batch_size, 10]` bundled with Softmax.
3. **Full Schema & Treatment Support:**
   Expand `DiseaseClass` Enum, `DISEASE_CLASSES` mapping, and `CARE_ADVICE` protocols in FastAPI and React UI to cover all 10 conditions.

## Consequences
- Farmers can diagnose any major tomato leaf pathology with specific, tailored next steps.
- The model avoids forcing unfamiliar tomato diseases into arbitrary 3-class buckets.
- The product remains 100% focused on tomatoes, preserving its single-crop domain specialization.
