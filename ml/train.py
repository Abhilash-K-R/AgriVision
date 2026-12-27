#!/usr/bin/env python3
"""
Two-stage transfer learning and fine-tuning script for AgriVision.
Trains a 10-class MobileNetV2 tomato leaf classifier with stratified leak-free
train/val splitting, field-oriented augmentations, frozen-head warmup, and top-block
backbone fine-tuning for well-calibrated probabilities.
"""

import argparse
from pathlib import Path
import random
import sys
import time

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
import torch.optim as optim
from torch.utils.data import DataLoader, Dataset, WeightedRandomSampler
from torchvision import models, transforms

# Force UTF-8 encoding for stdout on Windows
sys.stdout.reconfigure(encoding="utf-8")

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
MAX_PER_CLASS: int | None = None
SAMPLES_PER_EPOCH = 5000
STAGE1_EPOCHS = 3
STAGE2_EPOCHS = 5
STAGE3_EPOCHS = 3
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


def get_balanced_samples_and_splits(
    root_dir: Path = DATA_DIR,
    class_names: list[str] = TARGET_CLASSES,
    max_per_class: int | None = MAX_PER_CLASS,
    val_ratio: float = 0.2,
    seed: int = RANDOM_SEED,
) -> tuple[list[tuple[str, int]], list[tuple[str, int]]]:
    """Build stratified, leak-free train and validation sample lists before augmentation."""
    rng = random.Random(seed)
    train_samples: list[tuple[str, int]] = []
    val_samples: list[tuple[str, int]] = []

    for idx, class_name in enumerate(class_names):
        class_dir = Path(root_dir) / class_name
        class_paths: list[str] = []
        if class_dir.exists():
            for img_path in sorted(class_dir.iterdir()):
                if img_path.is_file() and img_path.suffix.lower() in [
                    ".jpg",
                    ".jpeg",
                    ".png",
                ]:
                    class_paths.append(str(img_path))

        rng.shuffle(class_paths)
        if max_per_class and len(class_paths) > max_per_class:
            class_paths = class_paths[:max_per_class]

        split_idx = int((1.0 - val_ratio) * len(class_paths))
        for p in class_paths[:split_idx]:
            train_samples.append((p, idx))
        for p in class_paths[split_idx:]:
            val_samples.append((p, idx))

    return train_samples, val_samples


def build_balanced_sampler(
    train_samples: list[tuple[str, int]],
    num_samples: int = SAMPLES_PER_EPOCH,
    seed: int = RANDOM_SEED,
) -> WeightedRandomSampler:
    """Create an inverse-frequency sampler so rare classes are drawn equally each epoch."""
    counts: dict[int, int] = {}
    for _, label in train_samples:
        counts[label] = counts.get(label, 0) + 1
    weights = [1.0 / counts[label] for _, label in train_samples]
    generator = torch.Generator().manual_seed(seed)
    return WeightedRandomSampler(
        weights=weights,
        num_samples=num_samples,
        replacement=True,
        generator=generator,
    )


class TomatoSampleDataset(Dataset):
    """Dataset wrapper reading image paths lazily and applying split-specific transforms."""

    def __init__(self, samples: list[tuple[str, int]], transform=None):
        self.samples = samples
        self.transform = transform

    def __len__(self) -> int:
        return len(self.samples)

    def __getitem__(self, idx: int):
        from PIL import Image

        path, target = self.samples[idx]
        img = Image.open(path).convert("RGB")
        if self.transform:
            img = self.transform(img)
        return img, target


def evaluate_epoch(model, loader, criterion, device) -> tuple[float, float]:
    """Compute validation loss and accuracy without gradient tracking."""
    model.eval()
    val_loss = 0.0
    correct_val = 0
    total_val = 0

    with torch.no_grad():
        for images, targets in loader:
            images, targets = images.to(device), targets.to(device)
            outputs = model(images)
            loss = criterion(outputs, targets)
            val_loss += loss.item() * images.size(0)
            _, preds = torch.max(outputs, 1)
            correct_val += (preds == targets).sum().item()
            total_val += targets.size(0)

    return val_loss / total_val, correct_val / total_val


def train_one_epoch(model, loader, criterion, optimizer, device) -> tuple[float, float]:
    """Run one training pass over the DataLoader."""
    model.train()
    running_loss = 0.0
    correct_train = 0
    total_train = 0

    for images, targets in loader:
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

    return running_loss / total_train, correct_train / total_train


def _generate_ood_batch(batch_size: int, rng: np.random.Generator, device) -> torch.Tensor:
    """Synthesize diverse non-leaf OOD tensors normalized like ImageNet inputs."""
    mean = torch.tensor([0.485, 0.456, 0.406], device=device).view(1, 3, 1, 1)
    std = torch.tensor([0.229, 0.224, 0.225], device=device).view(1, 3, 1, 1)
    imgs = []
    for i in range(batch_size):
        kind = i % 5
        if kind == 0:
            # Uniform random solid patch
            col = rng.uniform(0.0, 1.0, size=(1, 1, 3)).astype(np.float32)
            arr = np.broadcast_to(col, (IMAGE_SIZE, IMAGE_SIZE, 3)).copy()
        elif kind == 1:
            # Colored noise
            arr = rng.uniform(0.0, 1.0, size=(IMAGE_SIZE, IMAGE_SIZE, 3)).astype(np.float32)
        elif kind == 2:
            # Smooth linear ramp broadcast across full height
            ramp = np.broadcast_to(
                np.linspace(0.0, 1.0, IMAGE_SIZE, dtype=np.float32)[None, :, None],
                (IMAGE_SIZE, IMAGE_SIZE, 1),
            )
            c1 = rng.uniform(0.0, 1.0, size=(1, 1, 3)).astype(np.float32)
            c2 = rng.uniform(0.0, 1.0, size=(1, 1, 3)).astype(np.float32)
            arr = (ramp * c1 + (1.0 - ramp) * c2).astype(np.float32)
        elif kind == 3:
            # Geometric blocks / synthetic rectangles (without dark-spot leaves)
            arr = np.full((IMAGE_SIZE, IMAGE_SIZE, 3), rng.uniform(0.0, 0.4, 3), dtype=np.float32)
            x1, x2 = sorted(rng.integers(20, 200, size=2))
            y1, y2 = sorted(rng.integers(20, 200, size=2))
            arr[y1 : y2 + 10, x1 : x2 + 10] = rng.uniform(0.2, 1.0, size=3).astype(np.float32)
        else:
            # Checkerboard / striped textures
            grid = (np.indices((IMAGE_SIZE, IMAGE_SIZE)).sum(axis=0) // int(rng.integers(8, 32))) % 2
            c_a = rng.uniform(0.0, 1.0, size=3).astype(np.float32)
            c_b = rng.uniform(0.0, 1.0, size=3).astype(np.float32)
            arr = np.where(grid[:, :, None] == 0, c_a, c_b)
        imgs.append(torch.from_numpy(arr.transpose(2, 0, 1)))
    tensor = torch.stack(imgs, dim=0).to(device)
    return (tensor - mean) / std


def _extract_pooled_features(model, loader_or_tensor, device) -> tuple[torch.Tensor, torch.Tensor | None]:
    """Extract 1280-dim MobileNetV2 global-pooled embeddings in eval mode without BN drift."""
    model.eval()
    feats_list = []
    targets_list = []
    with torch.no_grad():
        if isinstance(loader_or_tensor, torch.Tensor):
            x = model.features(loader_or_tensor.to(device))
            x = nn.functional.adaptive_avg_pool2d(x, (1, 1)).flatten(1)
            return x, None
        for images, targets in loader_or_tensor:
            x = model.features(images.to(device))
            x = nn.functional.adaptive_avg_pool2d(x, (1, 1)).flatten(1)
            feats_list.append(x)
            targets_list.append(targets.to(device))
    return torch.cat(feats_list, dim=0), torch.cat(targets_list, dim=0)


def run_stage3_outlier_exposure(
    model,
    train_loader,
    val_loader,
    criterion,
    device,
    best_val_acc: float,
) -> float:
    """Calibrate classifier head against OOD inputs using frozen BN-safe embeddings."""
    print(
        "\n--- Stage 3: Fast Frozen-BN Outlier Exposure Calibration ---",
        flush=True,
    )
    for param in model.features.parameters():
        param.requires_grad = False
    model.features.eval()
    for param in model.classifier.parameters():
        param.requires_grad = True

    t_extract = time.perf_counter()
    tr_feats, tr_targets = _extract_pooled_features(model, train_loader, device)
    val_feats, val_targets = _extract_pooled_features(model, val_loader, device)

    ood_rng = np.random.default_rng(seed=999)
    ood_batches = [_generate_ood_batch(100, ood_rng, device) for _ in range(8)]
    ood_feats = torch.cat(
        [_extract_pooled_features(model, b, device)[0] for b in ood_batches], dim=0
    )

    check_ood_imgs = _generate_ood_batch(80, np.random.default_rng(seed=777), device)
    check_ood_feats, _ = _extract_pooled_features(model, check_ood_imgs, device)
    print(
        f"Extracted embeddings in {time.perf_counter() - t_extract:.1f}s "
        f"(train={len(tr_feats)}, val={len(val_feats)}, ood={len(ood_feats)}).",
        flush=True,
    )

    opt_s3 = optim.AdamW(model.classifier.parameters(), lr=2e-3, weight_decay=5e-4)
    num_classes = len(TARGET_CLASSES)
    total_steps = 80
    sched_s3 = optim.lr_scheduler.CosineAnnealingLR(opt_s3, T_max=total_steps)

    best_score = -1.0
    best_state = {k: v.clone() for k, v in model.state_dict().items()}
    best_calibrated_acc = best_val_acc

    assert tr_targets is not None and val_targets is not None

    for step in range(1, total_steps + 1):
        model.classifier.train()
        opt_s3.zero_grad()

        in_logits = model.classifier(tr_feats)
        loss_in = criterion(in_logits, tr_targets)

        ood_logits = model.classifier(ood_feats)
        uniform_dist = torch.full_like(ood_logits, 1.0 / num_classes)
        loss_ood = F.kl_div(
            F.log_softmax(ood_logits, dim=1),
            uniform_dist,
            reduction="batchmean",
        )

        loss = loss_in + 1.2 * loss_ood
        loss.backward()
        opt_s3.step()
        sched_s3.step()

        if step % 10 == 0 or step == total_steps:
            model.classifier.eval()
            with torch.no_grad():
                v_probs = F.softmax(model.classifier(val_feats), dim=1)
                v_conf, v_preds = v_probs.max(dim=1)
                v_acc = float((v_preds == val_targets).float().mean().item())
                v_cov = float((v_conf >= 0.70).float().mean().item())

                o_probs = F.softmax(model.classifier(check_ood_feats), dim=1)
                o_conf = o_probs.max(dim=1).values
                o_rej = float((o_conf < 0.70).float().mean().item())
                o_mean = float(o_conf.mean().item())

            print(
                f"[S3 step {step:2d}/{total_steps}] ValAcc={v_acc*100:.2f}% "
                f"Cov@0.70={v_cov*100:.1f}% | OOD MeanMax={o_mean:.3f} Rej@0.70={o_rej*100:.1f}%",
                flush=True,
            )

            # Balance high accuracy/coverage with strong out-of-scope rejection
            if v_acc >= 0.92:
                composite = o_rej * 0.6 + v_cov * 0.25 + v_acc * 0.15
                if composite > best_score:
                    best_score = composite
                    best_calibrated_acc = v_acc
                    best_state = {k: v.clone() for k, v in model.state_dict().items()}

    if best_score > 0:
        model.load_state_dict(best_state)
        torch.save(
            {
                "model_state_dict": model.state_dict(),
                "classes": TARGET_CLASSES,
                "num_classes": len(TARGET_CLASSES),
                "val_acc": best_calibrated_acc,
                "epoch": STAGE1_EPOCHS + STAGE2_EPOCHS + 1,
                "stage": "outlier_exposure",
            },
            BEST_MODEL_PATH,
        )
        print(
            f"  --> Saved OOD-calibrated checkpoint (Val Acc: {best_calibrated_acc*100:.2f}%)",
            flush=True,
        )
        return best_calibrated_acc

    return best_val_acc


def main():
    parser = argparse.ArgumentParser(description="Train 10-class AgriVision model")
    parser.add_argument(
        "--stage3-only",
        action="store_true",
        help="Run Stage 3 Outlier Exposure calibration starting from existing checkpoint.",
    )
    args = parser.parse_args()

    print("=" * 64)
    print("AgriVision: Two-Stage 10-Class MobileNetV2 Transfer Learning")
    print("=" * 64)

    if not DATA_DIR.exists():
        print(f"Dataset directory not found: {DATA_DIR}")
        return

    train_transform = transforms.Compose(
        [
            transforms.RandomResizedCrop(IMAGE_SIZE, scale=(0.45, 1.0), ratio=(0.8, 1.25)),
            transforms.RandomHorizontalFlip(),
            transforms.RandomVerticalFlip(),
            transforms.RandomRotation(30),
            transforms.RandomPerspective(distortion_scale=0.25, p=0.4),
            transforms.ColorJitter(brightness=0.35, contrast=0.35, saturation=0.30, hue=0.05),
            transforms.RandomApply(
                [transforms.GaussianBlur(kernel_size=3, sigma=(0.1, 1.5))],
                p=0.25,
            ),
            transforms.ToTensor(),
            transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
            transforms.RandomErasing(p=0.25, scale=(0.02, 0.12)),
        ]
    )

    val_transform = transforms.Compose(
        [
            transforms.Resize((IMAGE_SIZE, IMAGE_SIZE)),
            transforms.ToTensor(),
            transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
        ]
    )

    train_samples, val_samples = get_balanced_samples_and_splits()
    print(
        f"Stratified split: {len(train_samples)} train, {len(val_samples)} val "
        f"across {len(TARGET_CLASSES)} tomato classes (sampler={SAMPLES_PER_EPOCH}/epoch).",
        flush=True,
    )

    train_ds = TomatoSampleDataset(train_samples, transform=train_transform)
    val_ds = TomatoSampleDataset(val_samples, transform=val_transform)

    train_sampler = build_balanced_sampler(train_samples)
    train_loader = DataLoader(train_ds, batch_size=BATCH_SIZE, sampler=train_sampler, num_workers=0)
    val_loader = DataLoader(val_ds, batch_size=BATCH_SIZE, shuffle=False, num_workers=0)

    device = torch.device("cpu")
    print(f"Training on device: {device}", flush=True)

    model = models.mobilenet_v2(weights=models.MobileNet_V2_Weights.DEFAULT)
    model.classifier = nn.Sequential(
        nn.Dropout(p=0.25),
        nn.Linear(model.last_channel, len(TARGET_CLASSES)),
    )
    model.to(device)

    criterion = nn.CrossEntropyLoss(label_smoothing=0.02)
    best_val_acc = 0.0
    best_val_loss = float("inf")

    if args.stage3_only and BEST_MODEL_PATH.exists():
        ckpt = torch.load(BEST_MODEL_PATH, map_location="cpu")
        model.load_state_dict(ckpt["model_state_dict"])
        best_val_acc = float(ckpt.get("val_acc", 0.0))
        print(
            f"[OK] Loaded existing checkpoint ({best_val_acc*100:.2f}% val acc) for Stage 3.",
            flush=True,
        )
        best_val_acc = run_stage3_outlier_exposure(
            model, train_loader, val_loader, criterion, device, best_val_acc
        )
        print("=" * 64)
        print(f"[OK] Calibration complete. Final Validation Accuracy: {best_val_acc*100:.2f}%")
        return

    # Stage 1: Frozen backbone warmup for rapid classifier alignment
    print("\n--- Stage 1: Classifier Head Warmup (Frozen Backbone) ---")
    for param in model.features.parameters():
        param.requires_grad = False

    opt_s1 = optim.AdamW(model.classifier.parameters(), lr=5e-3, weight_decay=1e-4)
    sched_s1 = optim.lr_scheduler.CosineAnnealingLR(opt_s1, T_max=STAGE1_EPOCHS)

    for epoch in range(1, STAGE1_EPOCHS + 1):
        t0 = time.perf_counter()
        tr_loss, tr_acc = train_one_epoch(model, train_loader, criterion, opt_s1, device)
        val_loss, val_acc = evaluate_epoch(model, val_loader, criterion, device)
        sched_s1.step()
        dur = time.perf_counter() - t0
        print(
            f"[S1 {epoch}/{STAGE1_EPOCHS}] ({dur:.1f}s) | "
            f"Train Loss={tr_loss:.4f} Acc={tr_acc*100:.2f}% | "
            f"Val Loss={val_loss:.4f} Acc={val_acc*100:.2f}%"
        )
        if val_acc > best_val_acc or (val_acc == best_val_acc and val_loss < best_val_loss):
            best_val_acc = val_acc
            best_val_loss = val_loss
            torch.save(
                {
                    "model_state_dict": model.state_dict(),
                    "classes": TARGET_CLASSES,
                    "num_classes": len(TARGET_CLASSES),
                    "val_acc": val_acc,
                    "epoch": epoch,
                    "stage": "warmup",
                },
                BEST_MODEL_PATH,
            )
            print(f"  --> Saved best checkpoint (Val Acc: {val_acc*100:.2f}%)")

    # Stage 2: Fine-tune top inverted residual blocks (features[14:]) for leaf spot precision
    print("\n--- Stage 2: Fine-Tuning Top MobileNetV2 Blocks (features[14:]) ---")
    for param in model.features[14:].parameters():
        param.requires_grad = True

    opt_s2 = optim.AdamW(
        [
            {"params": model.features[14:].parameters(), "lr": 4e-4},
            {"params": model.classifier.parameters(), "lr": 1.5e-3},
        ],
        weight_decay=1e-4,
    )
    sched_s2 = optim.lr_scheduler.CosineAnnealingLR(opt_s2, T_max=STAGE2_EPOCHS)

    for epoch in range(1, STAGE2_EPOCHS + 1):
        t0 = time.perf_counter()
        tr_loss, tr_acc = train_one_epoch(model, train_loader, criterion, opt_s2, device)
        val_loss, val_acc = evaluate_epoch(model, val_loader, criterion, device)
        sched_s2.step()
        dur = time.perf_counter() - t0
        print(
            f"[S2 {epoch}/{STAGE2_EPOCHS}] ({dur:.1f}s) | "
            f"Train Loss={tr_loss:.4f} Acc={tr_acc*100:.2f}% | "
            f"Val Loss={val_loss:.4f} Acc={val_acc*100:.2f}%"
        )
        if val_acc > best_val_acc or (val_acc == best_val_acc and val_loss < best_val_loss):
            best_val_acc = val_acc
            best_val_loss = val_loss
            torch.save(
                {
                    "model_state_dict": model.state_dict(),
                    "classes": TARGET_CLASSES,
                    "num_classes": len(TARGET_CLASSES),
                    "val_acc": val_acc,
                    "epoch": STAGE1_EPOCHS + epoch,
                    "stage": "finetune",
                },
                BEST_MODEL_PATH,
            )
            print(f"  --> Saved best checkpoint (Val Acc: {val_acc*100:.2f}%)")

    if BEST_MODEL_PATH.exists():
        ckpt = torch.load(BEST_MODEL_PATH, map_location="cpu")
        model.load_state_dict(ckpt["model_state_dict"])

    best_val_acc = run_stage3_outlier_exposure(
        model, train_loader, val_loader, criterion, device, best_val_acc
    )

    print("=" * 64)
    print(f"[OK] Training complete. Best Validation Accuracy: {best_val_acc*100:.2f}%")
    print(f"Saved checkpoint to: {BEST_MODEL_PATH.resolve()}")


if __name__ == "__main__":
    main()
