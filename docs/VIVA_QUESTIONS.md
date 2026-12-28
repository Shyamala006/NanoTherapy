# Viva Questions and Answers

Questions an examiner is likely to ask, with answers grounded in what this repository
actually does. Where the honest answer is "we could not do that", it says so and explains
why, because a defended limitation scores better than a bluffed capability.

Live numbers: open the Model Comparison page or read `ml/reports/<task>/metrics.json`.
Quote the figures from there, not from memory.

---

## On the project's scope

**1. Your abstract says you classify six cancer types. Do you?**

No. We cover all six contexts in the interface, but only some have a trained model. Three
are blocked: brain and lung need a Kaggle API token that only the account owner can
create, and bone needs a manual download from The Cancer Imaging Archive with data-use
terms accepted in a browser. Each blocked context states its blocker on screen rather
than being quietly dropped.

**2. Why not train one model for all six cancers?**

Because they are different imaging modalities. Blood smear microscopy, dermoscopy, CT and
MRI share no feature space. A single network given all of them would learn to recognise
the imaging device, not the disease, and would score well for the wrong reason. We use a
modality-aware registry: one model per task, each with its own label set and metrics.

**3. Then why not report one overall accuracy?**

Averaging accuracy across tasks with different class counts, different modalities and
different difficulty produces a number that means nothing. An 85% on an 8-class blood
task and an 85% on a 7-class skin task are not commensurable. We report per task and
refuse to combine.

**4. Is your liver model detecting liver cancer?**

No, and this is important. It performs organ recognition on abdominal CT slices. The
dataset contains no tumour labels at all. The real liver task, LiTS tumour segmentation,
needs about 50 GB and this machine had 9.7 GB free. We label it organ recognition
everywhere rather than imply cancer detection.

**5. Your blood model classifies cell types. Is that leukaemia diagnosis?**

No. It classifies individual peripheral-blood cell types from morphology. A leukaemia
diagnosis needs blast percentage across a whole smear, plus flow cytometry, cytogenetics
and clinical context. Calling one cell an immature granulocyte is a morphological call,
not a diagnosis.

**6. The skin dataset has seven classes. Are all seven cancer?**

No. Only three are malignant or pre-malignant: actinic keratoses with intraepithelial
carcinoma, basal cell carcinoma, and melanoma. Melanocytic nevi, dermatofibroma, benign
keratoses and vascular lesions are benign, and melanocytic nevi dominate the dataset. We
keep the original seven labels rather than collapsing them into "cancer / not cancer",
which would misrepresent them.

---

## On methodology

**7. How do you prevent data leakage?**

We measure it rather than assume it is absent. Before every training run, `ml/data/audit.py`
computes a 64-bit difference hash for every image and compares splits, counting exact
duplicates and near-duplicates within a Hamming distance of 5 bits. The findings are
written into the metrics file next to the accuracy, so a score always travels with its
reason to doubt it. On BloodMNIST this found 5 exact duplicate images between train and
test and 3 between train and validation.

**8. The splits are official. Why audit them?**

Because "official" does not mean patient-grouped. HAM10000, which DermaMNIST derives
from, contains multiple images of the same lesion, and the MedMNIST split is not
documented as lesion-grouped. Near-duplicates of one lesion can therefore straddle train
and test, which inflates the test score. We state the test metric as an upper bound where
independence cannot be verified.

**9. How do you avoid tuning on the test set?**

Early stopping watches validation macro F1. The test split is loaded once, after the best
checkpoint has already been selected on validation. The code comments this explicitly
because it is the easiest discipline to break by accident.

**10. Why macro F1 and balanced accuracy rather than accuracy?**

Because these datasets are imbalanced. BloodMNIST ranges from 852 basophils to 2,330
neutrophils in training; DermaMNIST is roughly two-thirds melanocytic nevi. A model can
score well on accuracy while missing a small class almost entirely, so we also surface
the single weakest class by recall on every model.

**11. What is expected calibration error and why report it?**

It is the average gap between a model's stated confidence and its observed accuracy,
weighted by bin size. We report it because the interface shows probabilities. A model
that says 95% and is right 70% of the time is misleading even when its accuracy looks
acceptable. Our probabilities are raw softmax and are **not** calibrated, and the
interface says so next to every prediction.

**12. Why class weights in the loss?**

Because the rare classes are often the interesting ones. Without weighting, the optimiser
can reduce loss by ignoring a small class entirely.

**13. What augmentation did you use, and why so little?**

Horizontal flip and a small horizontal shift, applied inside the training loop only so it
can never touch validation or test. Little, because at 28px aggressive augmentation
destroys the small amount of signal present.

**14. Is your training reproducible?**

Yes. Seeds are fixed for Python, NumPy and PyTorch, deterministic algorithms are
requested, and the seed, architecture, learning rate, batch size, epoch count, split
sizes, library versions and wall time are all written into the metrics file.

**15. What does `--smoke-test` do, and why does it refuse to save a checkpoint?**

It trains on a real but small stratified subset so the pipeline can be verified in about
two minutes. It deliberately writes no checkpoint and marks its metrics
`evaluation_is_partial`, so a quick sanity run can never be mistaken for, or served as, a
full evaluation.

---

## On the system

**16. How does the application know a model exists?**

From the filesystem, not from configuration. `Task.has_artifact()` requires both a
checkpoint and a metrics file to be present. If the YAML claims `TRAINED_AND_EVALUATED`
but no artifact exists, the registry downgrades the status. Editing a config file cannot
make the system claim a model it does not have.

**17. What happens if I upload a photo of a cat?**

It will be decoded, resized and classified, and you will get a confident-looking
probability. This is a genuine limitation of all such systems: there is no
out-of-distribution detector. We mitigate it by stating the required modality next to
every task, flagging low confidence and narrow margins, and never presenting a
probability without its caveats. We do not claim to detect inappropriate input.

**18. What stops a malicious upload?**

Size is capped at 16 MB and checked before decoding. Pillow's pixel limit rejects
decompression bombs. Only JPEG, PNG, TIFF, BMP and WEBP are accepted. Images under 16px
are rejected. Checkpoints load with `weights_only=True`, so no pickled code can execute,
and only task IDs in the registry can reach a file path.

**19. If no model is trained, what does the analysis endpoint return?**

HTTP 409 with the status and the exact command that would enable it. There is no mock
inference path anywhere in the codebase. The test suite asserts this.

**20. Why is the nanomedicine explorer not connected to the predictions?**

Deliberately. Linking a predicted class to a drug would imply a treatment recommendation.
Treatment depends on stage, histology, molecular markers, organ function, prior therapy
and patient preference, none of which an image classifier sees. The catalogue is a
browsable library and the code never indexes it by prediction.

---

## On the simulation

**21. Are the numbers in the 3D scene real?**

No, and the scene now says so in an amber banner. Payload released, the depicted cell
state and the bystander-cell state are all driven by the animation timeline. They were
relabelled from percentages to scene descriptions during this work, because a percentage
reads as a measurement.

**22. One field used to say "healthy cells harmed: 0". What was wrong with that?**

It was the most misleading thing in the project. A constant zero implies demonstrated
selectivity, and nothing here demonstrates selectivity. It now reads "not bound" or
"passing, no binding", which describes what is drawn rather than asserting an outcome.

**23. Is the in-browser classifier in the simulation the same as your imaging models?**

No, and they must not be conflated. The in-browser one is a hand-written 9 → 16 → 6
network trained on **synthetic** biomarker samples drawn around published class means. It
does real gradient descent, which makes it a good teaching aid, but it has never seen
patient data. The imaging CNNs are the project's actual empirical result.

**24. Why use a carbon nanotube in the simulation?**

As a representative carrier geometry for the animation. It is worth noting that the
approved cancer nanomedicines are liposomes and albumin-bound particles, not nanotubes.
Carbon nanotube drug delivery remains preclinical, with unresolved questions about
biopersistence and toxicity.

**25. Does the simulation show how nanomedicine actually performs in patients?**

No. It shows the idealised mechanism. According to PubMed, the EPR effect that passive
targeting depends on is very limited and highly heterogeneous in human tumours even
though it works well in mouse models, which constrains the efficacy of approved
nanomedicines ([Zhou et al. 2022](https://doi.org/10.1016/j.addr.2022.114480)). In
practice, pegylated liposomal doxorubicin in relapsed ovarian cancer improved median
progression-free survival from 9.4 to 11.3 months
([Pujade-Lauraine et al., J Clin Oncol 2010](https://doi.org/10.1200/JCO.2009.25.7519)).
Real nanomedicine gains months and changes toxicity profiles; it does not produce the
clean kill the animation depicts.

---

## On limitations and next steps

**26. What is the single biggest weakness of this project?**

Image resolution. At 28px the models cannot see the structures a clinician grades. Every
metric should be read as a benchmark result on downsampled images, not as evidence of
diagnostic capability.

**27. What would you do with a GPU and more disk?**

Train at 224px on the full-resolution source datasets, which is where transfer learning
earns its place; attempt the LiTS liver segmentation task properly; and run repeated
seeds to report confidence intervals rather than single point estimates.

**28. Did you validate against clinicians or real patients?**

No. Nothing here has been tested prospectively, on hospital data, or against clinician
performance. That is exactly what the abstract means by requiring further scientific and
clinical validation.

**29. Could this be used in a clinic tomorrow?**

No, and it should not be. It is an academic prototype trained on downsampled public
benchmarks with uncalibrated probabilities, no out-of-distribution detection, no
regulatory clearance and no clinical validation. Every screen says so.

**30. What did you learn?**

That the hard part was not making a model produce a number. It was making the system
incapable of overstating that number: deriving status from disk rather than config,
measuring leakage instead of assuming clean splits, refusing to train on unavailable
data, and relabelling the animation values that read as measurements. The honesty
machinery is most of the engineering.

**31. The heatmap shows the model looking at the right part of the cell. Doesn't that prove it works?**

No, and this is the question most worth getting right. The overlay is Grad-CAM: it shows
where gradients for the predicted class concentrated at the last convolutional layer. Three
reasons that is not proof:

- **It is computed at 7x7 and upsampled 32x to 224px.** Every smooth curve on screen is
  bilinear interpolation. The model never saw a boundary there; the real evidence is 49
  numbers.
- **Attention is not reasoning.** A model can attend to the correct region and still
  classify it wrongly, which is exactly what happens on our misclassified basophil — the
  heatmap centres on the cell, and the answer is still wrong.
- **Saliency maps have failed published sanity checks.** Some methods produce nearly the
  same map for a trained network and one with randomised weights. We have not run those
  checks, so the honest claim is "this is where the gradients were", not "this is why".

It is in the interface because reviewers reasonably ask where the model looked, and
answering with the caveats attached is better than refusing. The caption on the page says
all of the above.

**32. Why does the caption say 7x7 when the image is 224 pixels?**

Because 7x7 is the truth. The Grad-CAM library returns a map already resized to the input
size, so reading its shape would report 28x28 and make the evidence look finer than it is.
We register a forward hook on the target layer and record that layer's own output shape
instead. A test asserts the reported grid is strictly coarser than the input, so the
caption cannot silently start overstating resolution again.
