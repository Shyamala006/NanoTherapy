# Architecture

Four layers, each with one job, arranged so that a claim cannot be made without the
evidence for it existing on disk.

```
data/dataset_registry.yaml ── the single declaration of what every task is
         │
         ▼
   ml/registry.py ── the only reader; derives status from the FILESYSTEM
         │
         ├──► scripts/download_datasets.py ── fetch, or explain the blocker
         ├──► ml/data/audit.py ───────────── measure duplicates and leakage
         ├──► ml/train.py ───────────────── train, evaluate, write artifacts
         └──► ml/predict.py ─────────────── load checkpoint, validate upload
                   │
                   ▼
            api/main.py ── FastAPI; no mock inference path exists
                   │
                   ▼
              web/ ── React console; renders status, never invents it
```

## The load-bearing design decision

**Status is derived from the filesystem, not from configuration.**

`Task.has_artifact()` returns true only when both a checkpoint and a metrics file exist.
`Task.effective_status()` downgrades a YAML claim of `TRAINED_AND_EVALUATED` when no
artifact backs it. Every layer above reads that function.

The consequence: editing a config file cannot make the system report a model it does not
have. This is what makes the dashboard trustworthy, and it is the decision everything else
depends on.

## Layer responsibilities

### Registry (`ml/registry.py`)

One reader for `dataset_registry.yaml`. Nothing else parses it, so a task's labels and
status mean the same thing in training, in the API and in the UI. Exposes
`to_public_dict()` as the only shape the API and frontend see.

### Data (`scripts/`, `ml/data/`)

`download_datasets.py` supports two providers. MedMNIST needs no account and works now;
Kaggle needs a token and, when absent, prints the exact steps rather than failing
obscurely. It checks free disk before starting and compares every label string against
the upstream dataset, aborting on any mismatch — this caught a punctuation difference
during development that would otherwise have silently mislabelled a class.

`loaders.py` normalises every provider to the same shape: `split -> (uint8 NHWC, int64 N)`.
Training therefore never knows where data came from. Note that it loads with
`download=False` on purpose, so training can never quietly fetch data that was supposed to
be downloaded deliberately.

`audit.py` computes a 64-bit difference hash per image and counts exact and near
duplicates within and across splits. Popcount uses a 256-entry byte lookup table; the
obvious 64-iteration bit-shift was about 100x slower and made the audit the slowest part
of a run.

### Models and training (`ml/`)

Two architectures: a plain `SmallCNN` baseline readable in one sitting, and
`TransferResNet18` with ImageNet weights. The baseline exists to answer "how much of the
score comes from the transfer learning?" — if the pretrained model cannot beat it, it is
not earning its place.

`train.py` enforces the discipline: audit first, early stopping on validation macro F1,
and the test split opened exactly once after model selection. `--smoke-test` runs on a
real subset and deliberately writes no checkpoint, so a two-minute run can never be
served as a full evaluation.

`metrics.py` has no default values. A metric that cannot be computed returns `None` with
the reason recorded, rather than a plausible-looking substitute. ROC AUC is computed only
where it is mathematically defined for the label set present.

### API (`api/main.py`)

Every endpoint reports real state. `/analyze` either runs a real checkpoint or returns 409
with the command that would enable it. The test suite asserts there is no path that
returns a fabricated prediction.

Safety: checkpoints load with `weights_only=True` so no pickled code executes; only task
IDs present in the registry can reach a file path; uploads are size-capped before
decoding and format-restricted after.

### Frontend (`web/`)

React 18, TypeScript strict, Tailwind v4, hash routing so the built bundle opens from a
filesystem without server rewrites — it gets demonstrated on a lecture-hall laptop.

The console renders status; it never computes it. `StatusBadge` is the single component
that turns a status string into a visual, so the four states look the same everywhere.
`IllustrativeNote` marks animation-derived values in amber wherever they appear.

`simulation.html` stays at the repository root as the single source of truth.
`web/scripts/sync-simulation.mjs` copies it into `web/public/` before dev and build; the
copy is gitignored so it cannot drift.

## Why there is no single multi-cancer model

A model spanning blood smear microscopy, dermoscopy, CT and MRI would learn to recognise
the imaging modality rather than disease, and would score well for the wrong reason. The
registry is modality-aware: each task declares its modality, each model sees only that
modality, and the API never averages metrics across tasks.
