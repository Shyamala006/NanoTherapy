#!/usr/bin/env python
"""Train and evaluate one registry task.

Discipline this script enforces:

  * the test split is untouched until the final model is chosen on validation
  * early stopping watches validation macro F1, never test
  * --smoke-test uses a real subset and is labelled as such in the output, so a
    two-minute run can never be mistaken for a full evaluation
  * the data audit runs first and its leakage findings are written into the metrics
    file, so the accuracy and the reason to doubt it live in the same place
  * everything needed to reproduce the run is saved next to the checkpoint

Usage:
    python -m ml.train --task blood_cell_bloodmnist --arch small_cnn --epochs 30
    python -m ml.train --task skin_lesion_dermamnist --arch resnet18 --smoke-test
"""
from __future__ import annotations

import argparse
import json
import platform
import random
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, TensorDataset

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ml.data.audit import audit_task, write_report  # noqa: E402
from ml.data.loaders import load_task, make_val_split  # noqa: E402
from ml.metrics import compute_metrics  # noqa: E402
from ml.models import build_model, count_parameters  # noqa: E402
from ml.registry import REPORT_ROOT, Task, load_registry  # noqa: E402

# ImageNet statistics, used for both models so inference preprocessing is identical.
MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)


def set_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.use_deterministic_algorithms(True, warn_only=True)


def to_tensor(images: np.ndarray, resize_to: int | None = None) -> torch.Tensor:
    """uint8 NHWC -> normalised float NCHW. The one place preprocessing is defined."""
    x = images.astype(np.float32) / 255.0
    if x.shape[-1] == 1:
        x = np.repeat(x, 3, axis=-1)          # grayscale -> 3ch for ImageNet stems
    x = (x - MEAN) / STD
    t = torch.from_numpy(x).permute(0, 3, 1, 2).contiguous()
    if resize_to and t.shape[-1] != resize_to:
        t = nn.functional.interpolate(t, size=(resize_to, resize_to),
                                      mode="bilinear", align_corners=False)
    return t


def augment(batch: torch.Tensor) -> torch.Tensor:
    """Training-only augmentation: horizontal flip and small shifts.

    Applied inside the loop so it can never touch validation or test.
    """
    if torch.rand(1).item() < 0.5:
        batch = torch.flip(batch, dims=[3])
    shift = int(torch.randint(-2, 3, (1,)).item())
    if shift:
        batch = torch.roll(batch, shifts=shift, dims=3)
    return batch


@torch.no_grad()
def predict(model: nn.Module, x: torch.Tensor, batch: int = 256) -> np.ndarray:
    model.eval()
    out = []
    for i in range(0, len(x), batch):
        out.append(torch.softmax(model(x[i:i + batch]), dim=1).cpu().numpy())
    return np.concatenate(out) if out else np.empty((0, 1))


def subsample(images: np.ndarray, labels: np.ndarray, n: int, seed: int = 0):
    """Stratified subsample for smoke tests - real data, just less of it."""
    if len(labels) <= n:
        return images, labels
    rng = np.random.default_rng(seed)
    per = max(1, n // len(np.unique(labels)))
    keep = np.concatenate([
        rng.permutation(np.flatnonzero(labels == c))[:per] for c in np.unique(labels)])
    rng.shuffle(keep)
    return images[keep], labels[keep]


def train_task(task: Task, arch: str, epochs: int, lr: float, batch_size: int,
               seed: int, smoke: bool, patience: int) -> dict:
    set_seed(seed)
    started = time.time()

    status = task.effective_status()
    if status == "UNAVAILABLE":
        raise SystemExit(
            f"REFUSING to train {task.task_id}: status is UNAVAILABLE.\n"
            f"{task.blocked_reason}")

    print(f"[1/5] loading {task.task_id}")
    splits = make_val_split(load_task(task), seed=seed)
    for name, (imgs, labs) in splits.items():
        print(f"      {name}: {imgs.shape} labels {labs.shape}")

    print("[2/5] auditing for duplicates and cross-split leakage")
    audit = audit_task(task, splits)
    audit_path = write_report(audit, REPORT_ROOT / task.task_id)
    for w in audit["warnings"]:
        print(f"      WARNING  {w}")
    if not audit["warnings"]:
        print("      no leakage or imbalance warnings")

    if smoke:
        print("[  ! ] SMOKE TEST - real data, small subset. NOT a full evaluation.")
        splits = {k: subsample(v[0], v[1], 600 if k == "train" else 300, seed)
                  for k, v in splits.items()}

    resize = 64 if arch == "resnet18" and task.image_size < 64 else None
    xtr, ytr = to_tensor(splits["train"][0], resize), torch.from_numpy(splits["train"][1])
    xva, yva = to_tensor(splits["val"][0], resize), torch.from_numpy(splits["val"][1])
    xte, yte = to_tensor(splits["test"][0], resize), torch.from_numpy(splits["test"][1])

    n_classes = len(task.class_names)
    model = build_model(arch, n_classes)

    # Class weights: these datasets are imbalanced and the rare classes are often the
    # clinically interesting ones.
    counts = np.bincount(splits["train"][1], minlength=n_classes).astype(np.float32)
    weights = torch.from_numpy((counts.sum() / np.maximum(counts, 1)) / n_classes)
    loss_fn = nn.CrossEntropyLoss(weight=weights.float())
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=max(1, epochs))
    loader = DataLoader(TensorDataset(xtr, ytr), batch_size=batch_size, shuffle=True)

    print(f"[3/5] training {arch} ({count_parameters(model):,} params) "
          f"for up to {epochs} epochs on CPU")
    history, best_f1, best_state, since_best = [], -1.0, None, 0
    from sklearn.metrics import f1_score

    for ep in range(1, epochs + 1):
        model.train()
        t0, total = time.time(), 0.0
        for xb, yb in loader:
            xb = augment(xb)
            opt.zero_grad()
            loss = loss_fn(model(xb), yb)
            loss.backward()
            opt.step()
            total += loss.item() * len(xb)
        sched.step()

        val_probs = predict(model, xva)
        val_f1 = float(f1_score(yva.numpy(), val_probs.argmax(1),
                                average="macro", zero_division=0))
        history.append({"epoch": ep, "train_loss": total / len(xtr),
                        "val_macro_f1": val_f1, "seconds": round(time.time() - t0, 1)})
        flag = ""
        if val_f1 > best_f1:
            best_f1, since_best = val_f1, 0
            best_state = {k: v.clone() for k, v in model.state_dict().items()}
            flag = "  <- best"
        else:
            since_best += 1
        print(f"      epoch {ep:>3}/{epochs}  loss {total/len(xtr):.4f}  "
              f"val macroF1 {val_f1:.4f}  {history[-1]['seconds']:.0f}s{flag}")
        if since_best >= patience:
            print(f"      early stop: no val improvement in {patience} epochs")
            break

    if best_state is not None:
        model.load_state_dict(best_state)

    # Test set opens only now, after model selection is finished.
    print("[4/5] evaluating on the held-out test split (first and only look)")
    test_probs = predict(model, xte)
    metrics = compute_metrics(yte.numpy(), test_probs, task.class_names)

    t0 = time.time()
    predict(model, xte[: min(256, len(xte))])
    latency_ms = (time.time() - t0) / max(1, min(256, len(xte))) * 1000

    run = {
        "task_id": task.task_id,
        "architecture": arch,
        "trained_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "smoke_test": smoke,
        "evaluation_is_partial": smoke,
        "epochs_requested": epochs,
        "epochs_run": len(history),
        "seed": seed,
        "learning_rate": lr,
        "batch_size": batch_size,
        "input_size": resize or task.image_size,
        "parameters": count_parameters(model),
        "class_names": task.class_names,
        "label_semantics": task.label_semantics,
        "split_provenance": task.split_provenance,
        "known_limitations": task.known_limitations,
        "split_sizes": {k: int(len(v[1])) for k, v in splits.items()},
        "pretrained_weights": (
            "torchvision ResNet18_Weights.IMAGENET1K_V1 (natural images, NOT medical)"
            if arch == "resnet18" else None),
        "best_val_macro_f1": best_f1,
        "history": history,
        "test_metrics": metrics,
        "data_audit": {"path": str(audit_path), "warnings": audit["warnings"],
                       "leakage": audit["leakage"]},
        "inference_latency_ms_per_image": round(latency_ms, 2),
        "total_seconds": round(time.time() - started, 1),
        "environment": {
            "python": platform.python_version(),
            "torch": torch.__version__,
            "device": "cpu",
            "threads": torch.get_num_threads(),
        },
        "disclaimer": (
            "Academic research prototype. These metrics come from a public benchmark "
            "dataset and say nothing about clinical performance. Not for diagnosis, "
            "screening, treatment selection, prognosis, or clinical use."),
    }

    print("[5/5] saving artifacts")
    task.artifact_dir.mkdir(parents=True, exist_ok=True)
    (REPORT_ROOT / task.task_id).mkdir(parents=True, exist_ok=True)

    if smoke:
        # A smoke run must not create artifacts the API would serve as real.
        print("      smoke test: metrics written, checkpoint NOT registered")
        (REPORT_ROOT / task.task_id / "smoke_metrics.json").write_text(
            json.dumps(run, indent=2), encoding="utf-8")
        return run

    torch.save({"state_dict": model.state_dict(), "arch": arch,
                "num_classes": n_classes, "class_names": task.class_names,
                "input_size": run["input_size"], "task_id": task.task_id}, task.checkpoint_path)
    task.metrics_path.write_text(json.dumps(run, indent=2), encoding="utf-8")
    print(f"      checkpoint -> {task.checkpoint_path}")
    print(f"      metrics    -> {task.metrics_path}")
    return run


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--task", required=True)
    ap.add_argument("--arch", default="small_cnn", choices=["small_cnn", "resnet18"])
    ap.add_argument("--epochs", type=int, default=30)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--batch-size", type=int, default=128)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--patience", type=int, default=8)
    ap.add_argument("--smoke-test", action="store_true",
                    help="real data, tiny subset, no checkpoint registered")
    a = ap.parse_args()

    task = load_registry()[a.task]
    run = train_task(task, a.arch, a.epochs, a.lr, a.batch_size, a.seed,
                     a.smoke_test, a.patience)
    m = run["test_metrics"]
    print(f"\n=== {task.task_id} / {a.arch} ===")
    print(f"test accuracy        {m['accuracy']:.4f}")
    print(f"balanced accuracy    {m['balanced_accuracy']:.4f}")
    print(f"macro F1             {m['macro_f1']:.4f}")
    print(f"calibration (ECE)    {m['expected_calibration_error']:.4f}")
    print(f"worst class          {m['worst_class']['label']} "
          f"(recall {m['worst_class']['recall']:.3f})")
    if run["smoke_test"]:
        print("\nSMOKE TEST - partial data. Not a full evaluation.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
