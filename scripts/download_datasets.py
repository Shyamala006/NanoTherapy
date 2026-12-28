#!/usr/bin/env python
"""Fetch the datasets named in data/dataset_registry.yaml.

Two providers:

  medmnist  Zenodo-hosted, CC-licensed, no account. Works out of the box.
  kaggle    Needs ~/.kaggle/kaggle.json, which only the account owner can create.

The script never pretends. If a download cannot happen it says exactly why and what
to do about it, then exits non-zero. It also refuses to start a download that would
leave the disk too full, because this machine has under 10 GB spare.

Usage:
    python scripts/download_datasets.py --list
    python scripts/download_datasets.py --all-available
    python scripts/download_datasets.py --task blood_cell_bloodmnist
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ml.registry import DATA_ROOT, Task, load_registry  # noqa: E402

MIN_FREE_GB = 2.0  # refuse to fill the disk completely


def free_gb(path: Path) -> float:
    path.mkdir(parents=True, exist_ok=True)
    return shutil.disk_usage(path).free / 1e9


def sha256_of(path: Path, limit_mb: int = 512) -> str:
    """Hash a file, capped so we do not spend minutes on a multi-GB archive."""
    h = hashlib.sha256()
    read = 0
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
            read += len(chunk)
            if read >= limit_mb * (1 << 20):
                break
    return h.hexdigest()


def check_space(task: Task) -> None:
    need = float(task.source.get("approx_size_mb", 0)) / 1000.0
    have = free_gb(DATA_ROOT)
    if have - need < MIN_FREE_GB:
        raise SystemExit(
            f"REFUSING: {task.task_id} needs about {need:.1f} GB and only {have:.1f} GB "
            f"is free. That would leave under {MIN_FREE_GB} GB.\n"
            f"Free some space, or point DATA_ROOT at a larger drive."
        )


def download_medmnist(task: Task) -> dict:
    """Pull a MedMNIST split trio. No credentials involved."""
    import medmnist
    from medmnist import INFO

    key = task.source["key"]
    if key not in INFO:
        raise SystemExit(f"{key!r} is not a MedMNIST dataset. Known: {sorted(INFO)}")

    info = INFO[key]
    root = DATA_ROOT / "medmnist"
    root.mkdir(parents=True, exist_ok=True)
    cls = getattr(medmnist, info["python_class"])

    # Verify the registry's labels against what the package actually ships, so a
    # stale registry can never silently mislabel predictions.
    upstream = {int(k): v for k, v in info["label"].items()}
    if upstream != task.labels:
        raise SystemExit(
            f"LABEL MISMATCH for {task.task_id}.\n"
            f"  registry: {task.labels}\n"
            f"  medmnist: {upstream}\n"
            f"Fix data/dataset_registry.yaml before training; wrong labels mean wrong "
            f"claims about what the model detects."
        )

    counts = {}
    for split in ("train", "val", "test"):
        ds = cls(split=split, download=True, size=task.image_size, root=str(root))
        counts[split] = int(len(ds.imgs))

    files = sorted(p for p in root.glob(f"{key}*.npz"))
    return {
        "provider": "medmnist",
        "key": key,
        "root": str(root),
        "files": [
            {"name": p.name, "bytes": p.stat().st_size, "sha256_first512mb": sha256_of(p)}
            for p in files
        ],
        "counts": counts,
        "labels": {str(k): v for k, v in upstream.items()},
        "license": info.get("license", task.source.get("license")),
    }


def download_kaggle(task: Task) -> dict:
    """Pull a Kaggle dataset, or explain precisely how to enable it."""
    cred = Path.home() / ".kaggle" / "kaggle.json"
    if not cred.is_file():
        raise SystemExit(
            f"BLOCKED: {task.task_id} needs a Kaggle API token, which is not present.\n"
            f"\nTo enable it:\n"
            f"  1. Sign in at https://www.kaggle.com/settings\n"
            f"  2. Under 'API', choose 'Create New Token' - it downloads kaggle.json\n"
            f"  3. Move it to {cred}\n"
            f"  4. Re-run: python scripts/download_datasets.py --task {task.task_id}\n"
            f"\nNothing was downloaded and no model will be marked trained."
        )

    import kaggle  # import deferred: it reads credentials at import time

    key = task.source["key"]
    dest = DATA_ROOT / task.cancer_context
    dest.mkdir(parents=True, exist_ok=True)
    kaggle.api.authenticate()
    kaggle.api.dataset_download_files(key, path=str(dest), unzip=True, quiet=False)

    images = [p for p in dest.rglob("*") if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".tif"}]
    if not images:
        raise SystemExit(
            f"{task.task_id}: download finished but no images were found under {dest}. "
            f"Not marking this as available."
        )
    return {
        "provider": "kaggle",
        "key": key,
        "root": str(dest),
        "image_count": len(images),
        "license": task.source.get("license"),
    }


def run(task: Task) -> dict:
    provider = task.source.get("provider")
    print(f"\n=== {task.task_id} ({provider}) ===")

    if provider == "tcia_manual":
        raise SystemExit(
            f"BLOCKED: {task.task_id} must be downloaded by hand.\n"
            f"  {task.source.get('homepage')}\n"
            f"The Cancer Imaging Archive requires accepting data-use terms in a browser, "
            f"which cannot be automated. {task.blocked_reason}"
        )

    check_space(task)
    if provider == "medmnist":
        return download_medmnist(task)
    if provider == "kaggle":
        return download_kaggle(task)
    raise SystemExit(f"{task.task_id}: unknown provider {provider!r}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--task", help="one task id from the registry")
    ap.add_argument("--all-available", action="store_true",
                    help="every task that needs no account (the MedMNIST ones)")
    ap.add_argument("--list", action="store_true", help="show tasks and exit")
    args = ap.parse_args()

    reg = load_registry()

    if args.list:
        print(f"{'task':<34} {'provider':<13} {'account?':<9} status")
        print("-" * 86)
        for t in reg.tasks.values():
            print(f"{t.task_id:<34} {str(t.source.get('provider')):<13} "
                  f"{'yes' if t.source.get('requires_account') else 'no':<9} "
                  f"{t.effective_status()}")
        print(f"\nFree space at {DATA_ROOT}: {free_gb(DATA_ROOT):.1f} GB")
        return 0

    if args.all_available:
        targets = reg.medmnist_tasks()
    elif args.task:
        targets = [reg[args.task]]
    else:
        ap.error("give --task, --all-available, or --list")

    manifest_path = DATA_ROOT / "download_manifest.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.is_file() else {}

    failures = []
    for task in targets:
        try:
            manifest[task.task_id] = run(task)
            c = manifest[task.task_id].get("counts") or {
                "images": manifest[task.task_id].get("image_count")}
            print(f"  OK  {c}")
        except SystemExit as exc:
            print(f"\n{exc}\n", file=sys.stderr)
            failures.append(task.task_id)

    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"\nmanifest -> {manifest_path}")

    if failures:
        print(f"blocked: {', '.join(failures)}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
