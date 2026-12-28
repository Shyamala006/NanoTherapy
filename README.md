# NanoTherapy

**AI-Based Nanomedicine for Multi-Cancer Diagnosis and Targeted Therapy**
Malla Reddy University · Data Science Batch 05

> **Academic research prototype. Not for diagnosis, screening, treatment selection,
> prognosis, or clinical use.**

Two halves, kept deliberately separate because they are different kinds of claim:

1. **Medical image classification** — real models, trained and evaluated here on public
   benchmark datasets, with per-task metrics and a measured data-leakage audit.
2. **A 3D targeted-delivery simulation** — a mechanism illustration with real drug
   payloads. Nothing in it is measured; it is an animation and labels itself as one.

---

## Quick start

Python 3.11+ and Node 18+ are required. On this machine `python` resolves to 3.8, so
use `py -3.11`.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Download the datasets that need no account (MedMNIST, CC-licensed, ~90 MB):

```powershell
.\.venv\Scripts\python.exe scripts\download_datasets.py --all-available
```

Train a model (CPU, roughly 20-60 minutes per task on four threads):

```powershell
.\.venv\Scripts\python.exe -m ml.train --task blood_cell_bloodmnist --arch small_cnn --epochs 40
```

Add `--smoke-test` for a two-minute run on a real subset. A smoke run deliberately
writes **no checkpoint**, so it can never be mistaken for a full evaluation.

Run the API and the console:

```powershell
.\.venv\Scripts\python.exe -m uvicorn api.main:app --port 8000
```

```powershell
cd web; npm install; npm run dev
```

The console opens at http://localhost:5173 and proxies `/api` to port 8000.

---

## What is actually built

Run `scripts/download_datasets.py --list` or open the Dashboard for live status. Status
is derived from files on disk, never from configuration, so nothing can claim to be
trained without a checkpoint and a metrics file to back it.

| Status | Meaning |
|---|---|
| `TRAINED_AND_EVALUATED` | A checkpoint and its metrics exist, produced by `ml/train.py` |
| `DATA_AVAILABLE_NOT_TRAINED` | Data downloaded and audited, no model yet |
| `EDUCATIONAL_ONLY` | No model will be trained; the UI explains the science |
| `UNAVAILABLE` | Blocked; `blocked_reason` says why in plain words |

### Known blockers on this machine

- **Brain MRI and lung histopathology** need a Kaggle API token. Put `kaggle.json` in
  `~/.kaggle/` and re-run the download script. The token can only be created by the
  account owner.
- **Liver tumour segmentation (LiTS)** is about 50 GB and cannot run here; 9.7 GB was
  free. A 28px organ-recognition task derived from the same source stands in, and is
  labelled as organ recognition, not cancer detection.
- **Bone osteosarcoma** requires a manual TCIA download with data-use terms accepted in
  a browser. It cannot be automated.

---

## Layout

```
simulation.html              The 3D scene. Self-contained, no build step. Single source
                             of truth; web/public/ gets a derived copy at build time.
data/dataset_registry.yaml   What every task is, what its labels mean, where data comes from
scripts/download_datasets.py Fetches data, or explains exactly why it cannot
ml/registry.py               The one reader of the registry
ml/data/audit.py             Duplicate and cross-split leakage measurement
ml/train.py                  Train + evaluate one task
ml/predict.py                Checkpoint loading and upload validation
ml/metrics.py                Metrics, computed only from real predictions
api/main.py                  FastAPI research API
evidence/                    Literature-backed nanomedicine catalogue
web/                         React + TypeScript research console
tests/                       pytest suite
docs/                        Audit, methodology, demo script, viva questions
```

Datasets, checkpoints and the virtual environment are gitignored. Every artifact is
reproducible from the scripts.

---

## Testing

```powershell
.\.venv\Scripts\python.exe -m pytest
cd web; npm run build
```

The suite checks the things that protect the project's central claim: that a status, a
label or a metric shown anywhere is the truth. It runs on a fresh clone with no trained
model present.

---

## Documentation

- [`docs/REPOSITORY_AUDIT.md`](docs/REPOSITORY_AUDIT.md) — measured environment audit and blockers
- [`docs/ABSTRACT_ALIGNMENT.md`](docs/ABSTRACT_ALIGNMENT.md) — what the abstract promised against what exists
- [`docs/SAFETY_AND_LIMITATIONS.md`](docs/SAFETY_AND_LIMITATIONS.md) — what this must never be used for
- [`docs/VIVA_QUESTIONS.md`](docs/VIVA_QUESTIONS.md) — examiner questions with answers
- [`docs/DEMO_SCRIPT.md`](docs/DEMO_SCRIPT.md) — how to present it

---

## Attribution

- **MedMNIST v2** — Yang et al., *Scientific Data* 2023, [10.1038/s41597-022-01721-8](https://doi.org/10.1038/s41597-022-01721-8). CC BY 4.0 (DermaMNIST: CC BY-NC 4.0).
- **ChEMBL** v34, EMBL-EBI, for drug identifiers and mechanisms.
- **PubMed** for literature metadata; every cited article carries its DOI link.
- **BodyParts3D** © DBCLS, CC BY 4.0, for anatomy geometry; female body from MakeHuman (CC0).
- **three.js** r160.
