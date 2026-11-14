#!/usr/bin/env python3
"""
Model evaluation and out-of-scope rejection analysis for AgriVision.
Generates comprehensive quantitative metrics (accuracy, precision, recall, F1,
confusion matrix, latency, out-of-scope rejection rate) and writes ml/metrics.json.
"""

import json
import time
import hashlib
import sys
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from typing import Dict, List, Any
import numpy as np
from PIL import Image
import onnxruntime as ort

from backend.app.services.inference import InferenceService, DISEASE_CLASSES

from ml.train import TomatoSubset, DATA_DIR, TARGET_CLASSES, RANDOM_SEED

METRICS_OUTPUT_PATH = Path("ml/metrics.json")
MODEL_PATH = Path("ml/models/agrivision_mobilenetv2.onnx")


def generate_distractor_images(num_samples: int = 50) -> List[bytes]:
    """Generate synthetic non-tomato distractors (noise, solid colors, gradient textures)."""
    np.random.seed(RANDOM_SEED)
    distractors: List[bytes] = []
    
    for i in range(num_samples):
        # Variety of out-of-distribution patterns
        if i % 4 == 0:
            # Gaussian color noise
            arr = np.random.randint(0, 256, (224, 224, 3), dtype=np.uint8)
        elif i % 4 == 1:
            # Solid soil / fabric / wall textures
            color = np.random.randint(50, 200, (3,), dtype=np.uint8)
            arr = np.full((224, 224, 3), color, dtype=np.uint8)
        elif i % 4 == 2:
            # Gradient pattern
            x = np.linspace(0, 255, 224, dtype=np.uint8)
            arr = np.tile(x, (224, 1))
            arr = np.stack([arr, np.flip(arr, axis=0), arr], axis=-1)
        else:
            # Geometric non-leaf shapes
            arr = np.zeros((224, 224, 3), dtype=np.uint8)
            arr[50:180, 50:180] = [180, 50, 50]
        
        img = Image.fromarray(arr)
        import io
        buf = io.BytesIO()
        img.save(buf, format="JPEG")
        distractors.append(buf.getvalue())
        
    return distractors


def main():
    print("=" * 60)
    print("AgriVision: Production Model Reliability Evaluation")
    print("=" * 60)

    service = InferenceService(str(MODEL_PATH))
    print(f"[OK] Model loaded. Checksum: {service.model_checksum}")

    # 1. Validation evaluation on held-out tomato dataset
    dataset = TomatoSubset(DATA_DIR, TARGET_CLASSES, max_per_class=200)
    import random
    indices = list(range(len(dataset)))
    random.seed(RANDOM_SEED)
    random.shuffle(indices)
    split_idx = int(0.8 * len(indices))
    val_indices = indices[split_idx:]
    print(f"Validation dataset size: {len(val_indices)} images")

    y_true: List[int] = []
    y_pred: List[int] = []
    confidences: List[float] = []
    latencies: List[float] = []

    # Map target classes to index
    target_to_idx = {name: idx for idx, name in enumerate(TARGET_CLASSES)}
    class_names = [DISEASE_CLASSES[i] for i in range(len(TARGET_CLASSES))]

    for idx in val_indices:
        img_path, true_label = dataset.samples[idx]
        with open(img_path, "rb") as f:
            img_bytes = f.read()

        t0 = time.perf_counter()
        pred_class, conf = service.predict(img_bytes)
        t1 = time.perf_counter()

        latencies.append((t1 - t0) * 1000.0) # in ms
        # Map pred_class back to index
        pred_idx = [k for k, v in DISEASE_CLASSES.items() if v == pred_class][0]
        
        y_true.append(true_label)
        y_pred.append(pred_idx)
        confidences.append(conf)

    y_true_arr = np.array(y_true)
    y_pred_arr = np.array(y_pred)
    conf_arr = np.array(confidences)

    overall_acc = float(np.mean(y_true_arr == y_pred_arr))
    print(f"[OK] Overall Validation Accuracy: {overall_acc * 100:.2f}%")

    # Confusion matrix
    num_classes = len(TARGET_CLASSES)
    cm = np.zeros((num_classes, num_classes), dtype=int)
    for t, p in zip(y_true, y_pred):
        cm[t, p] += 1

    per_class_metrics: Dict[str, Dict[str, float]] = {}
    for i in range(num_classes):
        c_name = DISEASE_CLASSES[i]
        tp = cm[i, i]
        fp = np.sum(cm[:, i]) - tp
        fn = np.sum(cm[i, :]) - tp

        prec = float(tp / (tp + fp)) if (tp + fp) > 0 else 0.0
        rec = float(tp / (tp + fn)) if (tp + fn) > 0 else 0.0
        f1 = float(2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0

        per_class_metrics[c_name] = {
            "precision": round(prec, 4),
            "recall": round(rec, 4),
            "f1_score": round(f1, 4),
            "support": int(np.sum(cm[i, :])),
        }
        print(f"  {c_name.ljust(25)}: P={prec:.2f}, R={rec:.2f}, F1={f1:.2f} (n={cm[i, :].sum()})")

    # 2. Out-of-Scope Rejection Testing
    distractor_bytes = generate_distractor_images(num_samples=100)
    rejected_count = 0
    distractor_confidences = []

    for d_bytes in distractor_bytes:
        _, conf = service.predict(d_bytes)
        distractor_confidences.append(conf)
        if service.should_reject(conf):
            rejected_count += 1

    rejection_rate = float(rejected_count / len(distractor_bytes))
    print(f"[OK] Out-of-Scope Rejection Rate: {rejection_rate * 100:.2f}% ({rejected_count}/{len(distractor_bytes)} rejected)")

    # 3. Latency benchmarks
    mean_latency = float(np.mean(latencies))
    p95_latency = float(np.percentile(latencies, 95))
    print(f"[OK] Latency Benchmark (CPU): Mean={mean_latency:.2f}ms, P95={p95_latency:.2f}ms")

    # 4. Threshold tuning analysis
    threshold_results = {}
    for th in [0.50, 0.60, 0.70, 0.75, 0.80]:
        accepted_mask = conf_arr >= th
        acc_at_th = float(np.mean(y_true_arr[accepted_mask] == y_pred_arr[accepted_mask])) if np.sum(accepted_mask) > 0 else 0.0
        cov_at_th = float(np.mean(accepted_mask))
        distractor_rej_at_th = float(np.mean(np.array(distractor_confidences) < th))

        threshold_results[str(th)] = {
            "tomato_accuracy": round(acc_at_th, 4),
            "tomato_coverage": round(cov_at_th, 4),
            "out_of_scope_rejection_rate": round(distractor_rej_at_th, 4),
        }

    metrics_payload = {
        "model_version": "v1.0.0-tomato10",
        "model_architecture": "MobileNetV2 + Transfer Learning with embedded Softmax",
        "model_checksum_sha256": service.model_checksum,
        "evaluation_timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "validation_samples": len(val_indices),
        "overall_accuracy": round(overall_acc, 4),
        "mean_latency_ms": round(mean_latency, 2),
        "p95_latency_ms": round(p95_latency, 2),
        "out_of_scope_rejection_rate_at_0_70": round(rejection_rate, 4),
        "per_class_metrics": per_class_metrics,
        "confusion_matrix": cm.tolist(),
        "threshold_tuning_analysis": threshold_results,
    }

    METRICS_OUTPUT_PATH.write_text(json.dumps(metrics_payload, indent=2))
    print(f"[OK] Metrics saved to {METRICS_OUTPUT_PATH.resolve()}")


if __name__ == "__main__":
    main()
