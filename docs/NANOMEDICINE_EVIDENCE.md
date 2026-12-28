# Nanomedicine Evidence

The machine-readable catalogue is `evidence/nanomedicine_catalog.json`, rendered by the
Nanomedicine Evidence page. Article metadata was retrieved from PubMed; every cited
article carries its DOI link, as required.

## This is a library, not a recommender

A predicted class never selects a drug, and no entry is presented as a suggested
treatment. Treatment selection depends on stage, histology, molecular markers, organ
function, prior lines of therapy, comorbidities and patient preference. An image
classifier sees none of those. Linking a prediction to a payload would imply a clinical
inference the system cannot make, so the code does not index the catalogue by prediction.

## The finding that reframes the project

According to PubMed, the **enhanced permeability and retention (EPR) effect** — the
mechanism by which nanoparticles are assumed to accumulate in tumours through leaky
vasculature — is robust in mouse xenografts but **very limited and highly heterogeneous in
human tumours**, producing unpredictable and inefficient extravasation and limiting the
therapeutic efficacy even of nanomedicines already approved for clinical use. Dense
extracellular matrix and high interstitial fluid pressure are among the barriers involved.

- Zhou Q, Li J, Xiang J, et al. Transcytosis-enabled active extravasation of tumor
  nanomedicine. *Adv Drug Deliv Rev.* 2022;189:114480.
  [10.1016/j.addr.2022.114480](https://doi.org/10.1016/j.addr.2022.114480)
- Kim J, Cho H, Lim DK, Joo MK, Kim K. Perspectives for Improving the Tumor Targeting of
  Nanomedicine via the EPR Effect in Clinical Tumors. *Int J Mol Sci.* 2023;24(12):10082.
  [10.3390/ijms241210082](https://doi.org/10.3390/ijms241210082)

**Why it matters here.** This project's 3D scene shows a carrier reaching a tumour and
releasing its payload. That is an idealisation of a mechanism that frequently
underperforms in patients. The simulation is therefore labelled a mechanism illustration,
not an expected outcome, and the application states this caveat on screen.

## What success actually looks like

Pegylated liposomal doxorubicin (Doxil/Caelyx) is the first approved nanomedicine and the
field's clearest success. It is a ~100 nm PEGylated liposome with **no ligand and no active
targeting** — it relies entirely on long circulation plus whatever EPR the tumour provides.

In platinum-sensitive relapsed ovarian cancer (CALYPSO, n=976), PLD plus carboplatin gave
median progression-free survival of **11.3 months versus 9.4 months** for carboplatin plus
paclitaxel (HR 0.821, 95% CI 0.72-0.94, p=0.005), with less alopecia, hypersensitivity and
sensory neuropathy but more hand-foot syndrome and mucositis.

- Pujade-Lauraine E, Wagner U, Aavall-Lundqvist E, et al. *J Clin Oncol.* 2010;28(20):3323-9.
  [10.1200/JCO.2009.25.7519](https://doi.org/10.1200/JCO.2009.25.7519)

With bevacizumab (AGO-OVAR 2.21, n=682), carboplatin-PLD-bevacizumab gave median PFS of
**13.3 versus 11.6 months** (HR 0.81, 95% CI 0.68-0.96, p=0.012).

- Pfisterer J, Shannon CM, Baumann K, et al. *Lancet Oncol.* 2020;21(5):699-709.
  [10.1016/S1470-2045(20)30142-X](https://doi.org/10.1016/S1470-2045(20)30142-X)

**The honest reading.** The nanoparticle formulation changed the **toxicity profile** more
than it transformed survival. The PFS gains are real, statistically significant and
clinically useful, but measured in months, not cures. This is what a successful cancer
nanomedicine actually looks like, and it is a more useful thing for a student to be able
to explain than an animation of a perfect kill.

## A note on the simulation's carrier

The scene depicts a carbon nanotube. Worth stating plainly: the approved cancer
nanomedicines are **liposomes and albumin-bound particles**, not nanotubes. Carbon nanotube
drug delivery remains preclinical, with unresolved questions about biopersistence and
toxicity. The nanotube is a representative carrier geometry chosen for the animation.

## Drug payloads

Identifiers, mechanisms and approval years were verified against **ChEMBL v34**. See
`evidence/nanomedicine_catalog.json` and the Nanomedicine Evidence page for the table.
Listing a drug there is mechanistic context for the animation, not a treatment
recommendation for any predicted class.
