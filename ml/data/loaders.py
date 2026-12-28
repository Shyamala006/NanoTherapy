"""Load a registry task's splits as numpy arrays.

Kept deliberately thin. Each provider returns the same shape of thing — a dict of
split name -> (images uint8 NHWC, labels int64 N) — so training code never needs to
know where the data came from.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from ml.registry import DATA_ROOT, Task

SPLITS = ("train", "val", "test")


def load_medmnist(task: Task) -> dict[str, tuple[np.ndarray, np.ndarray]]:
    import medmnist
    from medmnist import INFO

    key = task.source["key"]
    cls = getattr(medmnist, INFO[key]["python_class"])
    root = str(DATA_ROOT / "medmnist")

    out = {}
    for split in SPLITS:
        # download=False on purpose: training must never quietly fetch data. If it is
        # missing, scripts/download_datasets.py is the step that was skipped.
        ds = cls(split=split, download=False, size=task.image_size, root=root)
        imgs = np.asarray(ds.imgs)
        if imgs.ndim == 3:                      # grayscale -> add channel axis
            imgs = imgs[..., None]
        out[split] = (imgs, np.asarray(ds.labels).ravel().astype(np.int64))
    return out


def load_image_folder(task: Task) -> dict[str, tuple[np.ndarray, np.ndarray]]:
    """Kaggle-style class-per-directory layout, split by top-level folder.

    Only used once a Kaggle token exists. Written now so the path is ready.
    """
    from PIL import Image

    root = DATA_ROOT / task.cancer_context
    if not root.is_dir():
        raise FileNotFoundError(
            f"{task.task_id}: no data at {root}. Run "
            f"python scripts/download_datasets.py --task {task.task_id}")

    name_to_idx = {v: k for k, v in task.labels.items()}
    size = task.image_size
    out: dict[str, tuple[np.ndarray, np.ndarray]] = {}

    for split, aliases in (("train", ("train", "Training")), ("test", ("test", "Testing"))):
        base = next((root / a for a in aliases if (root / a).is_dir()), None)
        if base is None:
            continue
        imgs, labs = [], []
        for class_dir in sorted(p for p in base.iterdir() if p.is_dir()):
            idx = name_to_idx.get(class_dir.name)
            if idx is None:
                # Unknown folder name means the registry and the download disagree.
                raise ValueError(
                    f"{task.task_id}: folder {class_dir.name!r} is not a registry label "
                    f"({sorted(name_to_idx)}). Refusing to guess a mapping.")
            for p in sorted(class_dir.iterdir()):
                if p.suffix.lower() not in {".jpg", ".jpeg", ".png", ".tif", ".tiff"}:
                    continue
                with Image.open(p) as im:
                    imgs.append(np.asarray(im.convert("RGB").resize((size, size))))
                labs.append(idx)
        if imgs:
            out[split] = (np.stack(imgs), np.asarray(labs, dtype=np.int64))

    if "train" not in out:
        raise FileNotFoundError(f"{task.task_id}: no training images found under {root}")
    return out


def load_task(task: Task) -> dict[str, tuple[np.ndarray, np.ndarray]]:
    provider = task.source.get("provider")
    if provider == "medmnist":
        return load_medmnist(task)
    if provider == "kaggle":
        return load_image_folder(task)
    raise ValueError(f"{task.task_id}: cannot load provider {provider!r}")


def make_val_split(splits: dict, seed: int = 0, frac: float = 0.15) -> dict:
    """Carve a validation set out of train when the source has none.

    Stratified, so small classes survive. Only used for providers that ship just
    train/test; MedMNIST already supplies an official val split.
    """
    if "val" in splits:
        return splits
    imgs, labs = splits["train"]
    rng = np.random.default_rng(seed)
    val_idx = []
    for cls in np.unique(labs):
        idx = np.flatnonzero(labs == cls)
        rng.shuffle(idx)
        val_idx.append(idx[: max(1, int(len(idx) * frac))])
    val_idx = np.concatenate(val_idx)
    mask = np.ones(len(labs), dtype=bool)
    mask[val_idx] = False
    return {**splits,
            "train": (imgs[mask], labs[mask]),
            "val": (imgs[val_idx], labs[val_idx])}
