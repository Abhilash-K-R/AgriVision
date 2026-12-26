#!/usr/bin/env python3
"""
Full training script for AgriVision using PyTorch and MobileNetV2 transfer learning.
Trains on PlantVillage tomato leaf classes and saves best checkpoint.
"""

import os
import sys
import random
import time
import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, Subset
from torchvision import datasets, transforms, models
from pathlib import Path

# Force UTF-8 encoding for stdout on Windows
sys.stdout.reconfigure(encoding='utf-8')

# Reproducibility
RANDOM_SEED = 42
random.seed(RANDOM_SEED)
np.random.seed(RANDOM_SEED)
torch.manual_seed(RANDOM_SEED)

DATA_DIR = Path("ml/data/PlantVillageDataset/PlantVillage")
CHECKPOINT_DIR = Path("ml/checkpoints")
CHECKPOINT_DIR.mkdir(parents=True, exist_ok=True)
BEST_MODEL_PATH = CHECKPOINT_DIR / "best_model.pth"

BATCH_SIZE = 64
EPOCHS = 3
LEARNING_RATE = 0.001
IMAGE_SIZE = 224

# Explicit class ordering for 10-class tomato disease diagnosis
TARGET_CLASSES = [
    "Tomato_Bacterial_spot",
    "Tomato_Early_blight",
    "Tomato_healthy",
    "Tomato_Late_blight",
    "Tomato_Leaf_Mold",
    "Tomato_Septoria_leaf_spot",
    "Tomato_Spider_mites_Two_spotted_spider_mite",
    "Tomato__Target_Spot",
    "Tomato__Tomato_mosaic_virus",
    "Tomato__Tomato_YellowLeaf__Curl_Virus",
]


class TomatoSubset(torch.utils.data.Dataset):
    """Custom dataset loader for tomato disease classification with deterministic indexing."""

    def __init__(self, root_dir, class_names, transform=None, max_per_class=None):
        self.samples = []
        self.transform = transform
        self.class_to_idx = {name: idx for idx, name in enumerate(class_names)}

        for class_name in class_names:
            class_dir = Path(root_dir) / class_name
            idx = self.class_to_idx[class_name]
            class_samples = []
            if class_dir.exists():
                for img_path in sorted(class_dir.iterdir()):
                    if img_path.is_file() and img_path.suffix.lower() in [".jpg", ".jpeg", ".png"]:
                        class_samples.append((str(img_path), idx))
            if max_per_class and len(class_samples) > max_per_class:
                random.seed(RANDOM_SEED)
                class_samples = random.sample(class_samples, max_per_class)
            self.samples.extend(class_samples)

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, idx):
        from PIL import Image
        path, target = self.samples[idx]
        img = Image.open(path).convert("RGB")
        if self.transform:
            img = self.transform(img)
        return img, target


def main():
    print("=" * 60)
    print("AgriVision: Real MobileNetV2 Transfer Learning Training")
    print("=" * 60)

    if not DATA_DIR.exists():
        print(f"Dataset directory not found: {DATA_DIR}")
        return

    # Image transformations matching production preprocessing
    train_transform = transforms.Compose([
        transforms.Resize((IMAGE_SIZE, IMAGE_SIZE)),
        transforms.RandomHorizontalFlip(),
        transforms.RandomRotation(15),
        transforms.ColorJitter(brightness=0.2, contrast=0.2),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
    ])

    val_transform = transforms.Compose([
        transforms.Resize((IMAGE_SIZE, IMAGE_SIZE)),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
    ])

    dataset = TomatoSubset(DATA_DIR, TARGET_CLASSES, max_per_class=200)

    print(f"Total dataset images found: {len(dataset)}")
    for name, idx in dataset.class_to_idx.items():
        count = sum(1 for _, t in dataset.samples if t == idx)
        print(f"  Class [{idx}] {name}: {count} images")

    # Leak-free 80/20 train/val split with fixed seed
    indices = list(range(len(dataset)))
    random.seed(RANDOM_SEED)
    random.shuffle(indices)
    split_idx = int(0.8 * len(indices))
    train_indices = indices[:split_idx]
    val_indices = indices[split_idx:]

    train_dataset = TomatoSubset(DATA_DIR, TARGET_CLASSES, transform=train_transform, max_per_class=200)
    val_dataset = TomatoSubset(DATA_DIR, TARGET_CLASSES, transform=val_transform, max_per_class=200)


    train_subset = Subset(train_dataset, train_indices)
    val_subset = Subset(val_dataset, val_indices)

    train_loader = DataLoader(train_subset, batch_size=BATCH_SIZE, shuffle=True, num_workers=0)
    val_loader = DataLoader(val_subset, batch_size=BATCH_SIZE, shuffle=False, num_workers=0)

    print(f"Train samples: {len(train_subset)}, Val samples: {len(val_subset)}")

    device = torch.device("cpu")
    print(f"Training on device: {device}")

    # Load pre-trained MobileNetV2
    model = models.mobilenet_v2(weights=models.MobileNet_V2_Weights.DEFAULT)

    # Freeze feature extractor layers
    for param in model.features.parameters():
        param.requires_grad = False

    # Replace classifier head (1280 -> 3)
    model.classifier = nn.Sequential(
        nn.Dropout(p=0.2),
        nn.Linear(model.last_channel, len(TARGET_CLASSES))
    )
    model.to(device)

    criterion = nn.CrossEntropyLoss()
    optimizer = optim.Adam(model.classifier.parameters(), lr=LEARNING_RATE)

    best_val_acc = 0.0

    for epoch in range(1, EPOCHS + 1):
        start_time = time.time()
        model.train()
        running_loss = 0.0
        correct_train = 0
        total_train = 0

        for batch_idx, (images, targets) in enumerate(train_loader):
            images, targets = images.to(device), targets.to(device)
            optimizer.zero_grad()
            outputs = model(images)
            loss = criterion(outputs, targets)
            loss.backward()
            optimizer.step()

            running_loss += loss.item() * images.size(0)
            _, preds = torch.max(outputs, 1)
            correct_train += (preds == targets).sum().item()
            total_train += targets.size(0)

        train_loss = running_loss / total_train
        train_acc = correct_train / total_train

        # Validation phase
        model.eval()
        val_loss = 0.0
        correct_val = 0
        total_val = 0

        with torch.no_grad():
            for images, targets in val_loader:
                images, targets = images.to(device), targets.to(device)
                outputs = model(images)
                loss = criterion(outputs, targets)
                val_loss += loss.item() * images.size(0)
                _, preds = torch.max(outputs, 1)
                correct_val += (preds == targets).sum().item()
                total_val += targets.size(0)

        val_loss = val_loss / total_val
        val_acc = correct_val / total_val
        duration = time.time() - start_time

        print(
            f"Epoch [{epoch}/{EPOCHS}] ({duration:.1f}s) | "
            f"Train Loss: {train_loss:.4f}, Train Acc: {train_acc*100:.2f}% | "
            f"Val Loss: {val_loss:.4f}, Val Acc: {val_acc*100:.2f}%"
        )

        if val_acc > best_val_acc:
            best_val_acc = val_acc
            torch.save({
                'model_state_dict': model.state_dict(),
                'classes': TARGET_CLASSES,
                'num_classes': len(TARGET_CLASSES),
                'val_acc': val_acc,
                'epoch': epoch
            }, BEST_MODEL_PATH)

            print(f"  --> Saved new best checkpoint with Val Acc: {val_acc*100:.2f}%")

    print("=" * 60)
    print(f"[OK] Training complete. Best Validation Accuracy: {best_val_acc*100:.2f}%")
    print(f"Saved checkpoint to: {BEST_MODEL_PATH.resolve()}")

if __name__ == "__main__":
    main()
