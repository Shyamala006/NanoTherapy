# Demo Script

A 10-12 minute walkthrough for a faculty presentation. The ordering is deliberate: show
the honest framing before the impressive visuals, so the simulation is received as an
illustration rather than as a result.

## Before you start

```powershell
.\.venv\Scripts\python.exe -m uvicorn api.main:app --port 8000
```
```powershell
cd web; npm run dev
```

Open http://localhost:5173. Have one test image ready, saved from the dataset matching a
trained task. Check the Dashboard first: it tells you which models actually exist today.

## 1 · Dashboard (90 seconds)

Open with the amber banner at the top of the screen. Say it is on every page.

> "This classifies medical images and simulates targeted drug delivery. It is a research
> prototype. Everything you'll see is measured on this machine, and where something
> couldn't be built, the system says so rather than hiding it."

Point at the trained-model count and the six-context grid. Name one blocked context and
read its blocker aloud. **This is the strongest moment of the demo** — showing the gaps
first establishes that the numbers that follow can be trusted.

## 2 · Dataset Observatory (2 minutes)

Show provenance, licence and class balance. Then the leakage section.

> "We didn't assume the official split was clean. We hashed every image and compared
> splits. On the blood dataset that found five exact duplicates between train and test.
> That inflates the score slightly, so the number is reported next to the accuracy."

Examiners respond well to measured self-criticism.

## 3 · Model Comparison (2 minutes)

Walk one model: accuracy, balanced accuracy, macro F1, calibration error, weakest class.

> "We report per task and never average across tasks. Blood smears, dermoscopy and CT
> share no feature space, so a combined accuracy would be meaningless."

Point at the weakest class.

> "Overall accuracy hides this. On imbalanced data a model can look good while missing
> most of a small class."

## 4 · Image Analysis Lab (2 minutes)

Choose a task, upload the image, run it. While the result shows, read one caveat aloud.

> "The prediction never appears without these. Probabilities are raw softmax and are not
> calibrated, so the confidence figure overstates reliability."

If someone asks what happens with an unrelated image: answer honestly that it returns a
confident wrong answer, that there is no out-of-distribution detector, and that this is a
known limitation rather than a solved problem. Offer to demonstrate it.

## 5 · 3D Simulation (3 minutes)

The visual centrepiece. Read the amber note before starting the animation.

Let it play through the dive, the bloodstream and receptor binding. Then point at the
scene-state panel.

> "These say 'scene state', not percentages. They're driven by the timeline. An earlier
> version showed 'healthy cells harmed: zero', which implied selectivity we haven't
> demonstrated, so it was changed."

Then deliver the key scientific point:

> "This shows the idealised mechanism. In real patients the EPR effect that passive
> targeting relies on is far weaker than in mice. Liposomal doxorubicin in relapsed
> ovarian cancer improved median progression-free survival from 9.4 to 11.3 months. Real
> nanomedicine gains months and changes toxicity, it doesn't produce this clean a kill."

## 6 · Nanomedicine Evidence (1 minute)

Show that each claim carries a DOI link. Make the design point explicit:

> "This is a library, not a recommender. A predicted class never selects a drug, because
> treatment depends on stage, histology, molecular markers and clinical context, none of
> which an image classifier sees."

## 7 · Research Report (1 minute)

Generated live from the API. Show the abstract-alignment table and the "what was not
built" section. Print to PDF if a submission artefact is wanted.

## Questions to prepare for

Read `VIVA_QUESTIONS.md`. The four most likely:

- *Do you really classify six cancers?* No. Say which three, and the blockers.
- *Why not one model?* Different modalities, no shared feature space.
- *Are the simulation numbers real?* No, and the screen says so.
- *Can this be used clinically?* No, and explain why not.

Answering these crisply is worth more than any accuracy figure.
