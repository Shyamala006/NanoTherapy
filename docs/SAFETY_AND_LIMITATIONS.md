# Safety and Limitations

> **Academic research prototype. Not for diagnosis, screening, treatment selection,
> prognosis, or clinical use.**

## What this must never be used for

- Diagnosing, screening or ruling out cancer in any person.
- Selecting, recommending or withholding treatment.
- Estimating prognosis.
- Triaging patients or prioritising care.
- Any clinical decision, including as a "second opinion".

If anyone proposes using it for any of the above, the correct answer is no. It is trained
on downsampled public benchmark images, has uncalibrated probabilities, no
out-of-distribution detection, no clinical validation and no regulatory clearance.

## Technical limitations, stated plainly

**Resolution.** MedMNIST images are pre-resized to 28-224px. The dermoscopic structures a
dermatologist grades, and the cytological detail a haematologist reads, are not present
at that size. These are benchmark results on downsampled images.

**Split provenance.** Official benchmark splits are used, but patient-level independence
cannot be verified for every dataset. DermaMNIST inherits HAM10000's multiple-images-per-
lesion structure, and the split is not documented as lesion-grouped, so near-duplicates
of one lesion may straddle train and test. Where independence is unverifiable, the test
metric is an upper bound and is labelled as one.

**Measured leakage.** The audit found 5 exact duplicate images between train and test in
BloodMNIST and 3 between train and validation. Small, but non-zero, and reported.

**Calibration.** Probabilities are raw softmax outputs. Expected calibration error is
reported precisely so the gap between stated confidence and observed accuracy is visible.
A confidence value is not a likelihood of disease.

**No out-of-distribution detection.** Upload an unrelated photograph and the model will
return a confident answer. There is no mechanism to detect that an input is outside the
training distribution. This is disclosed rather than mitigated, because mitigating it
properly is a research problem in itself.

**Class imbalance.** The weakest class by recall is surfaced on every model, because
overall accuracy hides a class the model misses entirely.

**Hardware.** CPU only, no GPU. This caps model size and input resolution, and makes
full-resolution transfer learning impractical here.

**Label meaning.** Several datasets' labels do not mean what a casual reading suggests:
the brain MRI set's "tumour" classes include frequently benign meningioma and pituitary
adenoma; the liver task is organ recognition with no tumour labels; the blood task
classifies cell types, not leukaemia. Original label semantics are preserved everywhere.

## The nanomedicine half

The 3D simulation is a mechanism illustration. No nanoparticle was synthesised, no
delivery was measured, no selectivity was demonstrated. On-screen values come from the
animation timeline and are marked as scene state.

The field's central difficulty is disclosed in the application: according to PubMed, the
EPR effect underpinning passive tumour targeting is robust in mouse xenografts but very
limited and highly heterogeneous in human tumours, which constrains the efficacy even of
approved nanomedicines ([Zhou et al., Adv Drug Deliv Rev
2022](https://doi.org/10.1016/j.addr.2022.114480); [Kim et al., Int J Mol Sci
2023](https://doi.org/10.3390/ijms241210082)).

## Data handling

- No patient identifiers are stored. The datasets used carry none.
- Uploaded images are held in memory for inference and are not written to disk or logged.
- No image or prediction is transmitted to any external service.
- Datasets and checkpoints are gitignored; nothing medical is committed.

## Deliberate design constraints

- A predicted class never selects a drug. The evidence catalogue is not indexed by
  prediction.
- No mock inference path exists. Without a checkpoint the API returns 409.
- Status is derived from files on disk, so configuration cannot claim a model that does
  not exist.
- Training refuses to start on a task whose status is `UNAVAILABLE`.
- Label strings are compared against the upstream dataset and any mismatch aborts the
  download, so a stale registry cannot mislabel predictions.
