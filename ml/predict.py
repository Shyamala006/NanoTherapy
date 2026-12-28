"""Load a trained checkpoint and run inference on one uploaded image.

Safety rules this module enforces:

  * checkpoints load with weights_only=True - no arbitrary pickle execution
  * only this repo's own artifact directory is readable; no caller-supplied paths
  * uploads are decoded by Pillow with a hard pixel cap, so a decompression bomb
    is rejected rather than exhausting memory
  * a prediction always travels with its task's caveats, so no consumer can
    display a bare confident number
"""
from __future__ import annotations

import io
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Any

import numpy as np
import torch
from PIL import Image

from ml.models import build_model
from ml.saliency import gradcam_overlay
from ml.registry import Task, load_registry

# A 50 MP cap. Normal medical images are far below this; a decompression bomb is not.
Image.MAX_IMAGE_PIXELS = 50_000_000
MAX_UPLOAD_BYTES = 16 * 1024 * 1024
ALLOWED_FORMATS = {"JPEG", "PNG", "TIFF", "BMP", "WEBP"}

MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)


class InvalidImage(ValueError):
    """Raised for anything wrong with an upload. Message is safe to show a user."""


class ModelUnavailable(RuntimeError):
    pass


@dataclass
class Prediction:
    task_id: str
    display_name: str
    modality: str
    predicted_label: str
    predicted_index: int
    probabilities: dict[str, float]
    confidence: float
    margin: float
    low_confidence: bool
    caveats: list[str] = field(default_factory=list)
    model_info: dict[str, Any] = field(default_factory=dict)
    saliency: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "task_id": self.task_id,
            "display_name": self.display_name,
            "modality": self.modality,
            "predicted_label": self.predicted_label,
            "predicted_index": self.predicted_index,
            "probabilities": self.probabilities,
            "confidence": self.confidence,
            "confidence_margin": self.margin,
            "low_confidence": self.low_confidence,
            "caveats": self.caveats,
            "model": self.model_info,
            "saliency": self.saliency,
            "disclaimer": (
                "Academic research prototype. This is a benchmark-dataset model "
                "and its output is not a diagnosis, a screening result, or a basis "
                "for any clinical or treatment decision."),
        }


@lru_cache(maxsize=8)
def load_model(task_id: str):
    """Load and cache one task's checkpoint. Only registry tasks are reachable.

    Returns the model and checkpoint only. The Task is deliberately NOT cached
    here: caching it pinned a stale copy of the registry, so a corrected
    dataset_registry.yaml kept serving the old text until the process restarted.
    Callers look the Task up fresh.
    """
    task = load_registry()[task_id]          # KeyError for anything not registered
    path = task.checkpoint_path
    if not path.is_file():
        raise ModelUnavailable(
            f"{task_id} has no trained checkpoint. Status: {task.effective_status()}. "
            f"{task.blocked_reason or 'Run: python -m ml.train --task ' + task_id}")

    # weights_only=True: tensors only, no pickled objects, no code execution.
    ckpt = torch.load(path, map_location="cpu", weights_only=True)
    model = build_model(ckpt["arch"], int(ckpt["num_classes"]))
    model.load_state_dict(ckpt["state_dict"])
    model.eval()
    return model, ckpt


def decode_image(raw: bytes) -> Image.Image:
    if not raw:
        raise InvalidImage("The uploaded file is empty.")
    if len(raw) > MAX_UPLOAD_BYTES:
        raise InvalidImage(
            f"File is {len(raw)/1e6:.1f} MB; the limit is {MAX_UPLOAD_BYTES/1e6:.0f} MB.")
    try:
        img = Image.open(io.BytesIO(raw))
        img.verify()                      # structural check; consumes the handle
        img = Image.open(io.BytesIO(raw))  # reopen for real use
    except Image.DecompressionBombError:
        raise InvalidImage("Image dimensions are too large to process safely.")
    except Exception:
        raise InvalidImage(
            "That file could not be read as an image. Supported: JPEG, PNG, TIFF, BMP, WEBP.")

    if img.format not in ALLOWED_FORMATS:
        raise InvalidImage(
            f"Format {img.format!r} is not accepted. Use JPEG, PNG, TIFF, BMP or WEBP.")
    w, h = img.size
    if w < 16 or h < 16:
        raise InvalidImage(f"Image is {w}x{h}px, too small to classify.")
    return img.convert("RGB")


def preprocess(img: Image.Image, size: int) -> torch.Tensor:
    arr = np.asarray(img.resize((size, size), Image.BILINEAR), dtype=np.float32) / 255.0
    arr = (arr - MEAN) / STD
    return torch.from_numpy(arr).permute(2, 0, 1).unsqueeze(0).contiguous()


def build_caveats(task: Task, confidence: float, margin: float,
                  metrics: dict | None) -> list[str]:
    """Everything a reader needs in order not to over-trust this number."""
    out: list[str] = []
    if task.label_semantics:
        out.append(task.label_semantics)
    if confidence < 0.60:
        out.append(
            f"Low confidence ({confidence:.0%}). The model is close to guessing here.")
    elif margin < 0.15:
        out.append(
            f"The top two classes are within {margin:.0%} of each other, so this "
            f"prediction is not well separated.")
    if metrics:
        tm = metrics.get("test_metrics", {})
        acc, mf1 = tm.get("accuracy"), tm.get("macro_f1")
        if acc is not None:
            out.append(
                f"Benchmark test accuracy {acc:.1%}, macro F1 {mf1:.1%} on "
                f"{tm.get('n_samples')} held-out images at "
                f"{metrics.get('input_size')}px.")
        ece = tm.get("expected_calibration_error")
        if ece is not None and ece > 0.05:
            out.append(
                f"Probabilities are poorly calibrated (ECE {ece:.2f}); the stated "
                f"confidence overstates reliability.")
        worst = tm.get("worst_class")
        if worst and worst.get("recall", 1) < 0.6:
            out.append(
                f"Weakest class is {worst['label']} at {worst['recall']:.0%} recall - "
                f"this model misses most of those.")
    for w in (metrics or {}).get("data_audit", {}).get("warnings", []):
        out.append(f"Data audit: {w}")
    out.extend(task.known_limitations)
    return out


def predict_image(task_id: str, raw: bytes) -> Prediction:
    model, ckpt = load_model(task_id)
    # Read the task fresh so registry edits take effect without a restart.
    task = load_registry(refresh=True)[task_id]
    img = decode_image(raw)
    x = preprocess(img, int(ckpt.get("input_size", task.image_size)))

    with torch.no_grad():
        probs = torch.softmax(model(x), dim=1)[0].numpy()

    order = probs.argsort()[::-1]
    top, second = int(order[0]), int(order[1]) if len(order) > 1 else int(order[0])
    names = ckpt.get("class_names", task.class_names)
    confidence = float(probs[top])
    margin = float(probs[top] - probs[second]) if second != top else 1.0
    metrics = task.load_metrics()
    # Returns None on any failure; an explainability extra never breaks a prediction.
    saliency = gradcam_overlay(model, x, top, img)

    return Prediction(
        task_id=task_id,
        display_name=task.display_name,
        modality=task.modality,
        predicted_label=names[top],
        predicted_index=top,
        probabilities={names[i]: round(float(probs[i]), 6) for i in range(len(names))},
        confidence=round(confidence, 6),
        margin=round(margin, 6),
        low_confidence=confidence < 0.60 or margin < 0.15,
        caveats=build_caveats(task, confidence, margin, metrics),
        model_info={
            "architecture": ckpt.get("arch"),
            "input_size": ckpt.get("input_size"),
            "trained_at": (metrics or {}).get("trained_at"),
            "pretrained_weights": (metrics or {}).get("pretrained_weights"),
        },
        saliency=saliency,
    )
