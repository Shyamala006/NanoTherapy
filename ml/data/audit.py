"""Dataset audit: integrity, balance, and cross-split leakage.

The point of this module is to measure the thing that most often makes medical-imaging
results look better than they are: the same image, or a near-copy of it, appearing in
both the training and test sets. When that happens the test score partly measures
memorisation.

We cannot fix a split we did not create. What we can do is measure the overlap and
publish the number, so every accuracy figure can be read next to its leakage risk.

Method: difference hash (dHash). Each image is reduced to a 64-bit fingerprint from
horizontal gradients. Identical images collide exactly; visually near-identical ones
land within a small Hamming distance. It is cheap, needs nothing beyond numpy, and is
robust to the mild brightness shifts that augmentation introduces.
"""
from __future__ import annotations

import json
from collections import Counter
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any

import numpy as np

# Two fingerprints within this Hamming distance are treated as the same picture.
# 0 is exact; 5 of 64 bits tolerates light recompression and brightness drift.
NEAR_DUPLICATE_BITS = 5


def _to_gray(images: np.ndarray) -> np.ndarray:
    """(N,H,W,C) or (N,H,W) uint8 -> (N,H,W) float32 luminance."""
    if images.ndim == 4:
        if images.shape[-1] == 3:
            return images.astype(np.float32) @ np.array([0.299, 0.587, 0.114], np.float32)
        return images[..., 0].astype(np.float32)
    return images.astype(np.float32)


def _resize_nearest(img: np.ndarray, h: int, w: int) -> np.ndarray:
    ys = (np.arange(h) * img.shape[0] // h).clip(0, img.shape[0] - 1)
    xs = (np.arange(w) * img.shape[1] // w).clip(0, img.shape[1] - 1)
    return img[ys][:, xs]


def dhash(images: np.ndarray, size: int = 8) -> np.ndarray:
    """Return one uint64 fingerprint per image."""
    gray = _to_gray(images)
    bits = np.empty((len(gray), size * size), dtype=bool)
    for i, img in enumerate(gray):
        small = _resize_nearest(img, size, size + 1)
        bits[i] = (small[:, 1:] > small[:, :-1]).ravel()
    weights = (1 << np.arange(size * size, dtype=np.uint64))
    return (bits.astype(np.uint64) * weights).sum(axis=1, dtype=np.uint64)


# Byte-wise popcount lookup. Bit-shifting 64 times in numpy is ~100x slower and
# made the blood audit (41M pairs) take minutes instead of seconds.
_BITS_PER_BYTE = np.array([bin(i).count("1") for i in range(256)], dtype=np.uint8)


def _popcount64(x: np.ndarray) -> np.ndarray:
    """Hamming weight of each uint64, via a 256-entry byte table."""
    as_bytes = np.ascontiguousarray(x, dtype=np.uint64).view(np.uint8)
    counts = _BITS_PER_BYTE[as_bytes].reshape(*x.shape, 8)
    return counts.sum(axis=-1, dtype=np.uint16)


def cross_split_overlap(a: np.ndarray, b: np.ndarray, max_bits: int = NEAR_DUPLICATE_BITS
                        ) -> dict[str, Any]:
    """How many images in `b` have a near-twin in `a`.

    Exact matches use set intersection. Near matches need a pairwise Hamming
    comparison, which we only attempt when the product of sizes is manageable.
    """
    set_a = set(a.tolist())
    exact = int(sum(1 for h in b.tolist() if h in set_a))

    near = None
    if max_bits > 0 and len(a) * len(b) <= 60_000_000:
        hits = 0
        # chunk to keep peak memory sane
        for start in range(0, len(b), 512):
            block = b[start:start + 512]
            dist = _popcount64(block[:, None] ^ a[None, :])
            hits += int((dist <= max_bits).any(axis=1).sum())
        near = hits

    return {
        "compared": int(len(b)),
        "exact_matches": exact,
        "exact_pct": round(100.0 * exact / max(1, len(b)), 3),
        "near_matches": near,
        "near_pct": None if near is None else round(100.0 * near / max(1, len(b)), 3),
        "near_threshold_bits": max_bits,
        "near_skipped_reason": None if near is not None else "pair count too large",
    }


@dataclass
class SplitStats:
    split: str
    n: int
    class_counts: dict[str, int]
    duplicate_pairs_within_split: int
    mean_pixel: float
    std_pixel: float


def audit_split(images: np.ndarray, labels: np.ndarray, class_names: list[str],
                split: str) -> SplitStats:
    flat = labels.ravel()
    counts = Counter(flat.tolist())
    hashes = dhash(images)
    _, first_idx, inverse_counts = np.unique(hashes, return_index=True, return_counts=True)
    dupes = int((inverse_counts - 1).sum())
    return SplitStats(
        split=split,
        n=int(len(images)),
        class_counts={class_names[k] if k < len(class_names) else str(k): int(v)
                      for k, v in sorted(counts.items())},
        duplicate_pairs_within_split=dupes,
        mean_pixel=round(float(images.mean()), 4),
        std_pixel=round(float(images.std()), 4),
    )


def audit_task(task, splits: dict[str, tuple[np.ndarray, np.ndarray]]) -> dict[str, Any]:
    """Full audit for one task. `splits` maps name -> (images, labels)."""
    names = task.class_names
    report: dict[str, Any] = {
        "task_id": task.task_id,
        "modality": task.modality,
        "image_size": task.image_size,
        "class_names": names,
        "label_semantics": task.label_semantics,
        "split_provenance": task.split_provenance,
        "splits": {},
        "leakage": {},
        "warnings": [],
    }

    hashes = {}
    for name, (imgs, labs) in splits.items():
        report["splits"][name] = asdict(audit_split(imgs, labs, names, name))
        hashes[name] = dhash(imgs)

    for other in ("val", "test"):
        if "train" in hashes and other in hashes:
            report["leakage"][f"train_vs_{other}"] = cross_split_overlap(
                hashes["train"], hashes[other])

    # Turn the measurements into plain warnings a reader can act on.
    for pair, res in report["leakage"].items():
        if res["exact_matches"] > 0:
            report["warnings"].append(
                f"{pair}: {res['exact_matches']} exact duplicate images "
                f"({res['exact_pct']}%). Test score is inflated by memorisation.")
        if res["near_matches"] and res["near_matches"] > res["exact_matches"]:
            report["warnings"].append(
                f"{pair}: {res['near_matches']} near-duplicates within "
                f"{res['near_threshold_bits']} bits ({res['near_pct']}%). Treat the "
                f"test score as an upper bound.")

    for name, s in report["splits"].items():
        counts = list(s["class_counts"].values())
        if counts and max(counts) / max(1, min(counts)) > 5:
            report["warnings"].append(
                f"{name}: class imbalance {max(counts)}:{min(counts)}. "
                f"Read macro F1 and per-class recall, not accuracy.")

    return report


def write_report(report: dict[str, Any], out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "data_audit.json"
    path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return path
