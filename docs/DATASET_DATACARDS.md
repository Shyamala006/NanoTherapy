# Dataset Data Cards

Authoritative detail lives in `data/dataset_registry.yaml`, and the Dataset Observatory
page renders it live together with measured audit results. This file is the narrative
summary.

Every card states the one thing most likely to be misread: what the labels actually mean.

---

## BloodMNIST — blood cell microscopy

- **Source:** MedMNIST v2 (`bloodmnist`), Zenodo, **no account required**
- **Licence:** CC BY 4.0
- **Size:** 11,959 train / 1,712 validation / 3,421 test, 28×28 RGB, ~36 MB
- **Classes (8):** basophil, eosinophil, erythroblast, immature granulocytes, lymphocyte,
  monocyte, neutrophil, platelet
- **Balance:** 852 (basophil) to 2,330 (neutrophil) in training

**What the labels mean.** These are individual peripheral-blood **cell types**, not a
leukaemia diagnosis. A leukaemia diagnosis needs blast percentage across a whole smear
plus flow cytometry, cytogenetics and clinical context.

**Measured leakage.** 5 exact duplicates train↔test (0.146%), 3 train↔validation (0.175%).

**Split provenance.** Official MedMNIST split. The upstream Acevedo et al. collection
publishes no per-patient identifiers, so patient-level independence **cannot be verified**.
Test metrics are an upper bound.

**Citations:** benchmark [10.1038/s41597-022-01721-8](https://doi.org/10.1038/s41597-022-01721-8) ·
original data [10.1016/j.dib.2020.105474](https://doi.org/10.1016/j.dib.2020.105474)

---

## DermaMNIST — skin lesion dermoscopy

- **Source:** MedMNIST v2 (`dermamnist`), derived from HAM10000, **no account required**
- **Licence:** **CC BY-NC 4.0** — non-commercial only, which suits academic use
- **Size:** 7,007 train / 1,003 validation / 2,005 test, 28×28 RGB, ~20 MB
- **Classes (7):** actinic keratoses and intraepithelial carcinoma, basal cell carcinoma,
  benign keratosis-like lesions, dermatofibroma, melanoma, melanocytic nevi, vascular lesions

**What the labels mean.** Only three of the seven are malignant or pre-malignant. The rest
are benign, and melanocytic nevi dominate at roughly two-thirds of the data. Calling all
seven "skin cancer" would be wrong.

**Leakage risk — the highest in this project.** HAM10000 contains **multiple images of the
same lesion** (`lesion_id`), and the MedMNIST split is not documented as lesion-grouped.
Near-duplicates of one lesion may therefore straddle train and test. The audit's
near-duplicate scan sizes this; read the Observatory page for the measured figure.

**Citations:** benchmark [10.1038/s41597-022-01721-8](https://doi.org/10.1038/s41597-022-01721-8) ·
original data [10.1038/sdata.2018.161](https://doi.org/10.1038/sdata.2018.161)

---

## OrganAMNIST — abdominal CT organ recognition

- **Source:** MedMNIST v2 (`organamnist`), derived from LiTS, **no account required**
- **Licence:** CC BY 4.0
- **Size:** 34,561 train / 6,491 validation / 17,778 test, 28×28, ~35 MB
- **Classes (11):** bladder, femur-left, femur-right, heart, kidney-left, kidney-right,
  liver, lung-left, lung-right, pancreas, spleen

**What the labels mean — read this carefully.** This is **organ recognition** on axial CT
slices. It is **not** liver cancer detection and contains **no tumour labels at all**. It
stands in for the liver context because the honest liver task, LiTS tumour segmentation,
needs roughly 50 GB and could not run on this machine. Presenting it as a liver-cancer
model would be a fabrication.

**Split provenance.** Official MedMNIST split, grouped by source CT volume.

**Citations:** benchmark [10.1038/s41597-022-01721-8](https://doi.org/10.1038/s41597-022-01721-8) ·
original data [10.1016/j.media.2022.102680](https://doi.org/10.1016/j.media.2022.102680)

---

## Blocked datasets

### Brain Tumor MRI — `masoudnickparvar/brain-tumor-mri-dataset`
**UNAVAILABLE: needs a Kaggle API token.** Four labels kept exactly as published: glioma,
meningioma, notumor, pituitary. **Meningioma and pituitary adenoma are frequently benign**,
so collapsing these into "brain cancer" would be clinically wrong. Assembled from several
sources, so scanner confounding is plausible and no patient identifiers exist.

### Lung histopathology — `andrewmvd/lung-and-colon-cancer-histopathological-images`
**UNAVAILABLE: needs a Kaggle API token.** Lung classes only (adenocarcinoma, benign,
squamous cell carcinoma). **Severe leakage risk:** LC25000's 25,000 images are augmented
from only 750 originals, so a random image split leaks heavily and produces near-perfect
scores. Without augmentation-family metadata, any score must be flagged optimistic.

### Osteosarcoma histopathology — TCIA
**UNAVAILABLE: manual browser download with data-use terms, and ~5 GB on a disk with 9.7 GB
free.** Tile labels (non-tumor, viable tumor, necrosis) are for **treatment-response
assessment in already-diagnosed disease**, not screening. Tiles come from very few
patients, so generalisation would be unproven.

---

## Policy

No dataset is committed to git. `scripts/download_datasets.py` reproduces everything from
documented sources, checks free disk before starting, and verifies every label string
against the upstream dataset — a mismatch aborts rather than silently mislabelling a class.
