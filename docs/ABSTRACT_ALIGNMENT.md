# Abstract Alignment

What the submitted abstract promised, and what this repository actually contains. Written
so an examiner can check each claim rather than take it on trust.

**Project:** AI-Based Nanomedicine for Multi-Cancer Diagnosis and Targeted Therapy
**Students:** Shalini Reddy (2311BS010033), Sai Shyamala (2311BS010064),
Sai Praneeth (2311BS010072), V. Jayanth (2311BS010097)
**Internal guide:** Dr. Srinivasa Rao Gundu, Associate Professor
**Institution:** Malla Reddy University, Data Science Batch 05

---

## Claim-by-claim

### 1. "AI/ML analysis of medical images and cancer data"

**Delivered, with its scope stated.**

Real convolutional models are trained and evaluated here on public benchmark datasets.
Training writes a checkpoint plus a metrics file; the console reads status from those
files, so nothing can report itself trained without them.

What this is *not*: the models see pre-resized benchmark images (28-224px), not
full-resolution clinical scans. The results are benchmark results. They say nothing about
performance on hospital data.

### 2. "Classifying blood, lung, brain, liver, bone and skin cancer"

**Partially delivered, and the gaps are visible rather than hidden.**

All six contexts appear in the console. Each carries its true status. Three are
reachable on this machine; three are blocked, each with a stated blocker:

| Context | What exists | Why not more |
|---|---|---|
| Blood | Blood cell microscopy, 8 cell types | — |
| Skin | Dermoscopy, 7 HAM10000 lesion classes | — |
| Liver | Abdominal CT **organ recognition**, 11 organs | LiTS tumour segmentation is ~50 GB; 9.7 GB was free |
| Brain | Nothing trained | Kaggle API token required, which only the account owner can create |
| Lung | Nothing trained | Same Kaggle token requirement |
| Bone | Nothing trained | TCIA requires a manual browser download with data-use terms accepted |

**An important correction to the abstract's framing.** The liver task here is organ
recognition, not liver-cancer detection. The dataset contains no tumour labels at all.
Presenting it as cancer detection would be a fabrication, so the console calls it organ
recognition everywhere.

### 3. "Six-cancer classification"

**Deliberately not implemented as a single model, and this is a scientific decision
rather than a shortfall.**

One model spanning blood smear microscopy, dermoscopy, CT and MRI would not learn
disease. Those modalities share no feature space, and a network given all of them learns
to recognise the imaging device. Each task therefore has its own model, its own label
set, and its own metrics. The console never averages them into one "cancer detection
accuracy", because such a number would be meaningless.

### 4. "Nanoparticles delivering drugs to cancer cells"

**Illustrative only, and labelled as such on screen.**

The 3D scene depicts a carbon-nanotube carrier binding a receptor and releasing a
payload. The drug payloads are real and verified against ChEMBL v34. The mechanism is a
real, published one.

But no nanoparticle was synthesised, no delivery efficiency was measured, and no
selectivity was demonstrated. Four on-screen values that previously read as measurements
(drug released, tumour viability, ligand match, healthy cells harmed) were relabelled as
scene state during this work. The worst of them was "healthy cells harmed: 0", a constant
zero that implied proven selectivity the project does not have.

**The caveat that matters most.** According to PubMed, the enhanced permeability and
retention (EPR) effect that passive nanoparticle targeting relies on is robust in mouse
xenografts but *very limited and highly heterogeneous in human tumours*, producing
unpredictable extravasation and limiting the efficacy even of approved nanomedicines
([Zhou et al., Adv Drug Deliv Rev 2022](https://doi.org/10.1016/j.addr.2022.114480);
[Kim et al., Int J Mol Sci 2023](https://doi.org/10.3390/ijms241210082)). The simulation
shows the idealised case. A student presenting it should be able to say so.

### 5. "Academic research prototype requiring further scientific and clinical validation"

**Honoured throughout.** The disclosure appears on every screen of the console, in every
metrics file, in every API response, and in the simulation footer.

---

## Two classifiers, never conflated

This repository contains two different things that both classify, and they must not share
a headline number:

| | In-browser biomarker MLP | Imaging CNNs |
|---|---|---|
| Lives in | `simulation.html` | `ml/` |
| Trained on | **Synthetic** samples drawn around published class means | **Real** benchmark medical images |
| Architecture | 9 → 16 → 6, hand-written in JavaScript | SmallCNN / ResNet18 in PyTorch |
| What it demonstrates | How a classifier behaves, as a teaching aid | Measured performance on a public benchmark |

The first is honest teaching material. The second is the project's actual empirical
result. Treating the first as evidence of diagnostic capability would be wrong, and the
console keeps them on separate pages.

---

## Summary

The abstract described an ambitious system. What was built is a smaller, verifiable
subset of it, with every gap documented and every number traceable to a training run on
this machine. Nothing was fabricated to close a gap. Where something could not be done,
the repository says what blocked it and what would unblock it.
