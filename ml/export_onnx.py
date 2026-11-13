#!/usr/bin/env python3
"""
Export trained PyTorch model checkpoint to ONNX format for AgriVision backend.
Includes Softmax activation in the exported graph so output is true normalized probabilities.
"""

import os
import sys
import torch
from torchvision import models
import torch.nn as nn
from pathlib import Path

# Force UTF-8 encoding for stdout on Windows
sys.stdout.reconfigure(encoding='utf-8')

CHECKPOINT_PATH = Path("ml/checkpoints/best_model.pth")
ONNX_OUTPUT_PATH = Path("ml/models/agrivision_mobilenetv2.onnx")
ONNX_OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

TARGET_CLASSES = [
    "Tomato_healthy",
    "Tomato_Early_blight",
    "Tomato_Late_blight",
]

class AgriVisionInferenceModel(nn.Module):
    """Wrapper that combines the trained model with Softmax for probability outputs."""
    def __init__(self, base_model):
        super().__init__()
        self.base_model = base_model
        self.softmax = nn.Softmax(dim=1)

    def forward(self, x):
        logits = self.base_model(x)
        return self.softmax(logits)

def main():
    print("=" * 60)
    print("AgriVision: Production ONNX Model Export")
    print("=" * 60)

    # Initialize MobileNetV2 architecture matching training
    model = models.mobilenet_v2(weights=None)
    num_classes = len(TARGET_CLASSES)
    model.classifier = nn.Sequential(
        nn.Dropout(p=0.2),
        nn.Linear(model.last_channel, num_classes)
    )

    if CHECKPOINT_PATH.exists():
        checkpoint = torch.load(CHECKPOINT_PATH, map_location="cpu")
        model.load_state_dict(checkpoint['model_state_dict'])
        val_acc = checkpoint.get('val_acc', 'N/A')
        if isinstance(val_acc, float):
            val_acc = f"{val_acc*100:.2f}%"
        print(f"[OK] Loaded trained checkpoint from {CHECKPOINT_PATH} (Val Acc: {val_acc})")
    else:
        print("[!] Warning: Checkpoint not found, exporting base architecture.")

    model.eval()

    # Wrap model with Softmax for direct probability outputs
    inference_model = AgriVisionInferenceModel(model)
    inference_model.eval()

    # Dummy input tensor for ONNX export (Batch=1, Channels=3, Height=224, Width=224)
    dummy_input = torch.randn(1, 3, 224, 224)

    # Export to ONNX
    torch.onnx.export(
        inference_model,
        dummy_input,
        str(ONNX_OUTPUT_PATH),
        export_params=True,
        opset_version=14,
        do_constant_folding=True,
        input_names=['input'],
        output_names=['output'],
        dynamic_axes={'input': {0: 'batch_size'}, 'output': {0: 'batch_size'}}
    )

    print(f"[OK] Production ONNX model with Softmax exported: {ONNX_OUTPUT_PATH.resolve()}")

if __name__ == "__main__":
    main()
