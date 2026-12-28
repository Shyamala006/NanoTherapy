"""Metrics computed from real predictions. Nothing here has a default value.

A metric that cannot be computed for a given task returns None and the reason is
recorded, rather than a plausible-looking number being substituted.
"""
from __future__ import annotations

from typing import Any

import numpy as np
from sklearn.metrics import (
    accuracy_score, balanced_accuracy_score, brier_score_loss, classification_report,
    confusion_matrix, f1_score, precision_recall_fscore_support, roc_auc_score,
    average_precision_score,
)


def expected_calibration_error(probs: np.ndarray, labels: np.ndarray,
                               bins: int = 10) -> float:
    """ECE: average gap between confidence and accuracy, weighted by bin size.

    Reported because the UI shows probabilities. A model that says 95% and is right
    70% of the time is misleading even when its accuracy looks fine.
    """
    conf = probs.max(axis=1)
    pred = probs.argmax(axis=1)
    correct = (pred == labels).astype(float)
    edges = np.linspace(0.0, 1.0, bins + 1)
    ece = 0.0
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (conf > lo) & (conf <= hi)
        if m.sum():
            ece += (m.sum() / len(conf)) * abs(correct[m].mean() - conf[m].mean())
    return float(ece)


def compute_metrics(labels: np.ndarray, probs: np.ndarray,
                    class_names: list[str]) -> dict[str, Any]:
    preds = probs.argmax(axis=1)
    n_classes = probs.shape[1]
    present = np.unique(labels)

    prec, rec, f1, support = precision_recall_fscore_support(
        labels, preds, labels=np.arange(n_classes), zero_division=0)

    out: dict[str, Any] = {
        "n_samples": int(len(labels)),
        "accuracy": float(accuracy_score(labels, preds)),
        "balanced_accuracy": float(balanced_accuracy_score(labels, preds)),
        "macro_f1": float(f1_score(labels, preds, average="macro", zero_division=0)),
        "weighted_f1": float(f1_score(labels, preds, average="weighted", zero_division=0)),
        "per_class": [
            {"label": class_names[i] if i < len(class_names) else str(i),
             "precision": float(prec[i]), "recall": float(rec[i]),
             "f1": float(f1[i]), "support": int(support[i])}
            for i in range(n_classes)
        ],
        "confusion_matrix": confusion_matrix(
            labels, preds, labels=np.arange(n_classes)).tolist(),
        "classification_report": classification_report(
            labels, preds, labels=np.arange(n_classes),
            target_names=class_names[:n_classes], zero_division=0, output_dict=True),
        "expected_calibration_error": expected_calibration_error(probs, labels),
        "calibration_note": (
            "Probabilities are raw softmax outputs and are NOT calibrated. ECE is "
            "reported so the gap between stated confidence and observed accuracy is "
            "visible. Do not read a confidence value as a likelihood of disease."),
    }

    # AUC only where it is mathematically defined for this label set.
    if len(present) < 2:
        out["roc_auc_macro"] = None
        out["auc_note"] = "only one class present in the evaluation set"
    elif n_classes == 2:
        out["roc_auc_macro"] = float(roc_auc_score(labels, probs[:, 1]))
        out["pr_auc"] = float(average_precision_score(labels, probs[:, 1]))
        out["auc_positive_class"] = class_names[1] if len(class_names) > 1 else "1"
    elif len(present) == n_classes:
        out["roc_auc_macro"] = float(
            roc_auc_score(labels, probs, multi_class="ovr", average="macro"))
        out["auc_note"] = "one-vs-rest, macro averaged"
    else:
        out["roc_auc_macro"] = None
        out["auc_note"] = (
            f"skipped: only {len(present)} of {n_classes} classes appear in this split")

    # Worst class is usually the interesting one; surface it so it is not buried.
    worst = min(out["per_class"], key=lambda c: (c["recall"], c["support"]))
    out["worst_class"] = worst

    return out
