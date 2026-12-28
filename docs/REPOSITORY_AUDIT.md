# Repository Audit

**Date:** 2026-12-29
**Branch audited:** `main` at `138b1b5`
**Auditor:** automated inspection plus measured runs on the development machine

This is Phase 1 of the build specification: establish what genuinely exists, what is
missing, what can be reused, and what is blocked — before any code is written. Every
number below was measured on this machine, not estimated.

---

## 1. What the repository actually contains

| Path | Status | Notes |
|---|---|---|
| `README.md` | Stub | Single line: `# NanoTherapy`. No install or run instructions. |
| `simulation.html` | Substantial, working | ~1,400 lines. Self-contained Three.js scene, no build step. |

There is **no** Python code, no backend, no frontend application, no tests, no CI, no
dataset tooling and no trained model in the repository. The entire machine-learning
half of the abstract is unimplemented.

### 1.1 `simulation.html` — reusable, keep it

A single self-contained HTML file loading three.js r160 and a 7.6 MB anatomy GLB from
CDNs. It already implements, and this must be preserved:

- A whole-body anatomy atlas (BodyParts3D © DBCLS, CC BY 4.0; female body MakeHuman CC0)
  with named organ meshes, loaded via GLTFLoader + MeshoptDecoder.
- A continuous camera dive from the body into a vessel lumen, through a tissue tunnel,
  and down an artery behind a nanotube carrier.
- Instanced red cells, white cells, receptors, cargo and drug particles.
- A seven-stage timeline with scrubber, play/pause and keyboard shortcuts.
- Post-processing (bloom, grain, lens falloff) with an automatic FPS escape hatch that
  disables it below 24 fps.
- A hand-written 9 → 16 → 6 MLP that trains in-browser on **synthetic** biomarker
  samples, with a confusion matrix over a held-out split.

**Important distinction for later phases.** The in-browser MLP is a real network doing
real gradient descent, but it is trained on *synthetic* samples drawn around class means
taken from published studies. It is **not** a medical-image model and must never be
presented as one. It is a teaching illustration of how a classifier behaves. The imaging
models built in later phases are separate artifacts and must be reported separately.

### 1.2 Misleading-claim review of the existing scene

The specification asks for illustrative animation values to be relabelled. Current state:

| Field | Current behaviour | Verdict |
|---|---|---|
| "Drug released %" | Driven by timeline progress | Illustrative — **needs relabelling** |
| "Tumour viability %" | Driven by timeline progress | Illustrative — **needs relabelling** |
| "Healthy cells harmed" | Constant 0 | **Misleading** — implies proven selectivity; must change |
| "Ligand match" | Driven by timeline progress | Illustrative — needs relabelling |
| Marker values, class probabilities, confusion matrix | Real output of the in-browser MLP | Genuine, but on synthetic data — already disclosed |

The page already carries an "Academic research prototype… Not a clinical tool" footer and
a per-class source list with DOI links. It does **not** currently claim cure or remission,
and there is no survival or response-rate figure. The three fields above are the real
work item: they read as measurements and are not.

---

## 2. Environment — measured, not assumed

| Component | Result |
|---|---|
| Python | 3.11.9 available via `py -3.11` (3.8.10 is the bare `python`) |
| Node / npm | v24.22.2 / 11.19.1 |
| numpy / scikit-learn / Pillow | 1.26.4 / 1.5.2 / 10.4.0, already present |
| PyTorch | **Installed during this audit:** 2.16.0+cpu, torchvision 0.29.2+cpu |
| GPU | **None.** `nvidia-smi` absent. CPU-only, 4 torch threads. |
| Disk `D:` (project) | **9.7 GB free** of 103 GB |
| Disk `C:` | 29 GB free of 373 GB |
| Kaggle CLI | Not installed |
| Kaggle credentials | **Absent.** No `~/.kaggle/kaggle.json` |
| Network | Reachable: pypi.org 200, zenodo.org 200, kaggle.com 200 |

---

## 3. Blockers, ranked by severity

### 3.1 BLOCKER — No Kaggle credentials

Every Priority-A dataset the specification names (brain MRI, HAM10000, LC25000,
leukemia) is hosted on Kaggle and requires an API token. The token must be generated
from the account owner's Kaggle settings page; it cannot be created programmatically.

**Consequence:** none of the four named datasets can be downloaded as things stand.
**Resolution:** the repository owner places `kaggle.json` at `~/.kaggle/kaggle.json`.
**This is the only blocker that requires a person.**

### 3.2 BLOCKER — Disk space rules out the liver task

`LiTS` is roughly 50 GB. With 9.7 GB free on the project drive and 29 GB on `C:`, the
Priority-B1 liver segmentation task **cannot** be done here at full scale. This is not a
scheduling problem; it is a physical one.

Disk budget against the named datasets:

| Dataset | Approx. size | Fits? |
|---|---|---|
| Brain Tumor MRI | ~150 MB | Yes |
| LC25000 (lung subset) | ~800 MB | Yes |
| Leukemia (mehradaria) | ~1 GB | Yes |
| HAM10000 | ~5.2 GB | Tight — would leave <5 GB free |
| LiTS liver | ~50 GB | **No** |
| Osteosarcoma (TCIA) | ~5 GB | Tight, and needs manual acceptance |

### 3.3 CONSTRAINT — CPU-only training

Measured on BloodMNIST (11,959 images, 28×28, batch 128):

- Small 3-block CNN: **~8 s/epoch**. 30 epochs ≈ 4 minutes.
- scikit-learn logistic-regression baseline: **73 s** to fit.

A ResNet18 at 224×224 on a 10k-image set would be roughly 20–40 minutes per epoch on
this hardware, which makes the specification's transfer-learning tier impractical at full
resolution. Smaller input sizes (64–96 px) keep it feasible. Full-resolution training is
a documented stretch goal requiring a GPU, not something to claim here.

---

## 4. The unblocking finding: MedMNIST v2

MedMNIST v2 is a curated collection of standardised biomedical image datasets, published
in *Scientific Data* (Yang et al., 2023), CC BY 4.0, hosted on Zenodo, **requiring no
account or token**. It is a legitimate, citable benchmark with published baselines — not a
substitute invented for convenience.

**This was verified end to end during the audit, not assumed:**

```
BloodMNIST downloaded in 17s, 35.5 MB on disk
train (11959, 28, 28, 3)   test (3421, 28, 28, 3)
8 classes: basophil, eosinophil, erythroblast, immature granulocytes,
           lymphocyte, monocyte, neutrophil, platelet
class counts: {0:852, 1:2181, 2:1085, 3:2026, 4:849, 5:993, 6:2330, 7:1643}

Baseline logistic regression → test accuracy 0.8205, macro F1 0.7980
Small CNN, 3 epochs        → test accuracy 0.6016 and rising (~8 s/epoch)
```

Those are real measured numbers from real medical images on held-out test data.

### 4.1 Coverage against the six required cancer contexts

| Context | MedMNIST option | Needs Kaggle? |
|---|---|---|
| Blood | **BloodMNIST** — 8 haematological cell types, 17k images | No |
| Skin | **DermaMNIST** — derived from HAM10000, same 7 lesion labels | No |
| Liver | **OrganAMNIST / OrganCMNIST / OrganSMNIST** — derived from LiTS CT | No |
| Lung | ChestMNIST (X-ray, not histopathology) — imperfect match | No |
| Brain | **No MedMNIST equivalent** | Yes — Kaggle brain MRI |
| Bone | **No MedMNIST equivalent** | Yes — TCIA osteosarcoma |

So MedMNIST covers three of the six contexts well and a fourth imperfectly. Brain and
bone genuinely require the Kaggle/TCIA route.

### 4.2 The honest limitation of this route

MedMNIST images are pre-resized (28/64/128/224 px available) and pre-split by the
benchmark authors. Two things must be documented rather than glossed over:

1. **Resolution.** Diagnostic detail is lost at 28 px. Results are benchmark results, not
   clinical-grade imaging results, and must be labelled as such.
2. **Split provenance.** The official splits come from the MedMNIST authors. Whether each
   is patient-grouped must be verified per dataset against the source paper and recorded
   in the data card — not assumed because a split is "official". DermaMNIST inherits
   HAM10000's multiple-images-per-lesion issue, which is a known leakage risk.

---

## 5. Specification acceptance criteria — current standing

| # | Criterion | Standing |
|---|---|---|
| 1 | `simulation.html` preserved and usable | **Met** — untouched, working |
| 2 | ≥2 real trained/evaluated checkpoints | **Achievable** via MedMNIST without Kaggle; blocked for the named Kaggle datasets |
| 3 | Modality-aware model registry | Achievable |
| 4 | Real image → backend → saved model → real result | Achievable |
| 5 | Six contexts shown with honest status | Achievable |
| 6 | Cited nanomedicine explorer | Achievable — PubMed connector already used successfully on this project |
| 7 | 3D never presents animation as outcome data | **Three fields need fixing** (§1.2) |
| 8 | Real, leakage-aware, per-task evaluation | Achievable, with split-provenance caveats documented |
| 9 | Safe failure on bad input | Achievable |
| 10 | Runs locally, pinned, documented | Achievable |
| 11 | No fabricated results or citations | Enforced by refusing to train on absent data |
| 12 | Prominent prototype disclosure | Partially present; to be carried into every new page |

**Criterion 2 is the pivot.** It is satisfiable today via MedMNIST. It is not satisfiable
via the specification's named datasets until a Kaggle token exists.

### Criterion 2: met, with measured numbers

`blood_cell_bloodmnist` trained to completion on this machine. These are measured on the
3,421-image test split, opened once, after training finished:

| Metric | Value |
|---|---|
| Test accuracy | 0.9714 |
| Balanced accuracy | 0.9701 |
| Macro F1 | 0.9689 |
| ROC AUC (one-vs-rest, macro) | 0.9985 |
| Expected calibration error | 0.0058 |
| Weakest class | immature granulocytes, recall 0.933 |

Architecture `small_cnn`, 141,096 parameters, 40 epochs in 1,218 s on 4 CPU threads;
best validation macro F1 at epoch 33. The leakage audit found 3 exact duplicate images
between train and val (0.175%) and 5 between train and test (0.146%); both are attached
to every prediction as caveats, because they inflate the test score.

What this number is **not**: it is cell-type recognition on 28x28 crops, not a leukaemia
diagnosis. See `label_semantics` for this task in `data/dataset_registry.yaml`.

Live end-to-end check through the running API: 8 held-out images at near-native
resolution, 7 classified correctly. The one miss (a basophil read as an immature
granulocyte) returned 0.548 confidence, so the calibration flagged its own uncertainty
rather than asserting a wrong answer confidently.

### The skin model is the cautionary result

`skin_lesion_dermamnist` (ResNet18, 11.2 M parameters, 20 of 25 epochs, 1,667 s) also
trained to completion. Its headline number should not be quoted on its own:

| Metric | Value |
|---|---|
| Test accuracy | 0.7426 |
| **Majority-class baseline** | **0.6690** |
| Balanced accuracy | 0.6331 |
| Macro F1 | 0.5877 |
| ROC AUC (OvR, macro) | 0.9197 |
| Expected calibration error | **0.1409** |

Melanocytic nevi are 66.9% of the test split. Predicting that one class for every image
scores 66.9%. The model scores 74.3%, so it is **7.4 points better than a constant
guess**, not 74% good. This is why the console shows macro F1 beside accuracy everywhere
and why the training script records a majority baseline at all.

Per-class recall, worst first:

| Class | Recall | n |
|---|---|---|
| dermatofibroma | 0.391 | 23 |
| actinic keratoses / intraepithelial carcinoma | 0.530 | 66 |
| **melanoma** | **0.592** | 223 |
| basal cell carcinoma | 0.602 | 103 |
| benign keratosis-like lesions | 0.686 | 220 |
| melanocytic nevi | 0.802 | 1341 |
| vascular lesions | 0.828 | 29 |

**The model misses 41% of melanomas.** That is the single most consequential number in
this project, and it is the opposite of the error a screening tool may make: a missed
melanoma is a missed cancer. Nothing in this repository should be described as skin
cancer detection on the strength of 74.3% accuracy.

Its ECE of 0.141 is 24x worse than the blood model's 0.006, so its confidence scores
overstate reliability as well. `build_caveats` surfaces that warning automatically above
the 0.05 threshold.

The leakage audit also found 41 near-duplicate images between train and test (2.0%), so
even these weak numbers are an upper bound.

### The liver model, and what it is not

`liver_organ_organamnist` (SmallCNN, 141 K parameters, 22 of 25 epochs, 1,728 s) is the
strongest of the three, on by far the largest test split:

| Metric | Value |
|---|---|
| Test accuracy | 0.9264 |
| Balanced accuracy | 0.9293 |
| Macro F1 | 0.9262 |
| ROC AUC (OvR, macro) | 0.9964 |
| Expected calibration error | 0.0206 |
| Test images | 17,778 |
| Classes | 11 |
| Majority-class baseline | 0.185 |

Unlike the skin model, balanced accuracy (0.929) **exceeds** accuracy (0.926) and macro F1
tracks both. There is no majority-class collapse here: the task is genuinely learned
across all eleven classes, with the majority class at only 18.5%.

**This is organ recognition, not cancer detection.** OrganAMNIST is derived from the LiTS
collection but uses only organ bounding boxes; it contains no tumour labels whatsoever.
A 92.6% here means the model can tell a kidney from a spleen on an axial CT slice. It
says nothing about liver cancer, and the dashboard must never be read as though it does.
This is the row most likely to be misread by someone skimming.

#### The informative failure: laterality

| Class | Recall |
|---|---|
| kidney-left | 0.770 |
| kidney-right | 0.866 |
| lung-left | 0.999 |
| lung-right | 0.994 |

The model separates left from right lung almost perfectly but confuses the two kidneys.
Both pairs are bilateral, so the difference is not about handedness in general: lungs
differ in shape and lobe count between sides, while kidneys are near mirror images and
are distinguished mainly by position in the slice. The model is reading organ appearance
and is weak on pure laterality.

That matters beyond this benchmark. A left/right confusion is a wrong-side error, which
in any real workflow is a serious class of mistake and is invisible in an accuracy
figure. It is a good illustration of why per-class recall is published next to every
headline number in this project.

The leakage audit found 7 exact duplicates between train and test (0.039%), the cleanest
of the three datasets.

---

## 6. Recommended sequencing

1. Build the data layer so it supports **both** sources: MedMNIST (works now) and Kaggle
   (activates when a token appears). Scripts must fail with instructions, never silently.
2. Train and evaluate **BloodMNIST** and **DermaMNIST** properly. Two genuine,
   reproducible models satisfy criterion 2.
3. Build the registry, API and upload validation against those real artifacts.
4. Fix the three misleading fields in the 3D scene (§1.2).
5. Build the frontend, showing all six contexts with honest per-module status.
6. Add brain (Kaggle) and lung when a token exists; mark liver segmentation
   **UNAVAILABLE — insufficient disk** and bone **UNAVAILABLE — manual TCIA access**,
   with the reasons recorded rather than hidden.

Two models that are genuinely reproducible beat six that are claimed. The specification
says the same thing, and the disk and credential facts above make the choice for us.

---

## 7. Risks to watch

- **Leakage via augmented duplicates.** LC25000 is augmented from far fewer originals; a
  random split inflates accuracy badly. Applies to DermaMNIST's per-lesion duplicates too.
- **Label-meaning drift.** "Tumour" in the brain MRI set includes meningioma and pituitary
  adenoma, which are frequently benign. Relabelling these as "brain cancer" would be wrong.
- **Resolution overclaim.** A 28 px benchmark result is not a diagnostic result.
- **The two classifiers getting conflated.** The in-browser synthetic-biomarker MLP and the
  imaging CNNs are different things and must never share a single headline accuracy.
- **Disk exhaustion.** 9.7 GB free. Any download step must check free space first.
