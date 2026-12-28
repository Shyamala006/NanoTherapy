# Future Scope

Ordered by what would most improve the project's honesty and usefulness, not by what
sounds most impressive.

## 1. Resolution — the single biggest limitation

Every current model trains on 28px images. The dermoscopic structures a dermatologist
grades and the cytological detail a haematologist reads are simply absent at that size.
Training at 224px on the full-resolution source datasets is the change that would most
alter the results, and it needs a GPU. Until then every metric should be read as a
benchmark result on downsampled images.

## 2. Unblock the three blocked contexts

- **Brain and lung:** place `kaggle.json` in `~/.kaggle/`. The download path and loaders
  are already written and tested; they activate as soon as the token exists.
- **Bone:** a manual TCIA download with data-use terms accepted in a browser, plus about
  5 GB of free disk.
- **Liver (the real task):** LiTS tumour segmentation needs roughly 50 GB. This would
  replace organ recognition with genuine cancer detection, and would mean adding a
  segmentation architecture and Dice-based metrics.

## 3. Leakage-aware splitting for LC25000

LC25000's 25,000 images are augmented from 750 originals. Before trusting any score,
recover the augmentation families by perceptual clustering and split by family rather than
by image. Expect the honest accuracy to be dramatically lower than a naive split suggests,
and report both to show why the discipline matters.

## 4. Calibration

Probabilities are currently raw softmax and overstate reliability. Temperature scaling
fitted on the validation split is cheap, well understood, and would make the confidence
figures mean something closer to what users read into them.

## 5. Out-of-distribution detection

Today an unrelated photograph returns a confident answer. A maximum-softmax-probability
baseline or energy-based score, with a threshold tuned on held-out non-medical images,
would let the interface say "this does not look like the expected modality" instead of
guessing. This is the change that would most reduce the chance of the system being
misused.

## 6. Explainability — partly built

Grad-CAM is now implemented (`ml/saliency.py`) and every prediction from a trained
checkpoint carries an overlay, shown in the Analysis Lab. It hooks the model's
`cam_target_layer` and reports that layer's **true** spatial resolution rather than the
upsampled image size, because stating `28x28` for a `7x7` map would overstate the
evidence in the very caption written to prevent that. A test enforces it.

What remains:

- **Sanity checks.** Published work shows some saliency methods produce near-identical
  maps for a trained network and one with randomised weights. Running the model-
  randomisation and label-randomisation tests would show whether these maps carry signal
  at all. Until that is done, the overlay is a visualisation, not evidence.
- **Dermoscopy artefact audit.** The original motivation stands: checking whether the
  skin model attends to the lesion or to a ruler, ink mark, or border artefact. That
  needs the skin checkpoint plus a hand-labelled sample of artefact-bearing images.
- **Higher-resolution attribution.** A `7x7` grid on a 28px input is too coarse to
  localise anything smaller than a nucleus. Training at a larger input size would do more
  for explainability than changing the attribution method.

## 7. Confidence intervals

Every metric is currently a single point estimate from one seed. Repeated seeds with
bootstrap confidence intervals on the test metrics would show how much of a difference
between two models is real.

## 8. Simulation fidelity

The scene could depict what the literature actually describes: heterogeneous and often
failed extravasation, a carrier that does not reach its target, clearance by the
mononuclear phagocyte system. A simulation that shows the mechanism failing would teach
more about nanomedicine than one that always succeeds.

## Not on this list

Clinical deployment, regulatory submission, or any use on real patient data. Those are
not next steps from here; they are a different project with different obligations, and
they would require prospective validation, ethics approval and clearance that this work
does not have.
