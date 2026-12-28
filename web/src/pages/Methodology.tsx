import { Card } from "../components/ui";

export default function Methodology() {
  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-[22px] font-semibold tracking-tight">Methodology &amp; Limitations</h1>
        <p className="mt-1 max-w-3xl text-[13px] leading-relaxed text-[#7f98ad]">
          AI-Based Nanomedicine for Multi-Cancer Diagnosis and Targeted Therapy.
          Malla Reddy University, Data Science Batch 05.
        </p>
      </header>

      <Card title="How models are trained and evaluated">
        <ol className="list-inside list-decimal space-y-2 text-[12.5px] leading-relaxed text-[#a8bccd]">
          <li>Data is downloaded from its documented source and its labels are compared,
              string by string, against the registry. Any mismatch aborts the run.</li>
          <li>A perceptual-hash audit measures duplicate and near-duplicate images within
              and across splits. Findings are written into the metrics file alongside the
              accuracy, so a score always travels with its reason to doubt it.</li>
          <li>Training watches validation macro F1 and stops early on no improvement. The
              test split is opened exactly once, after the final model is chosen.</li>
          <li>Class weights are applied because these datasets are imbalanced and the rare
              classes are often the interesting ones.</li>
          <li>Metrics reported: accuracy, balanced accuracy, macro and weighted F1,
              per-class precision/recall, confusion matrix, ROC AUC where defined, and
              expected calibration error.</li>
        </ol>
      </Card>

      <Card title="Why there is no single six-class classifier">
        <p className="text-[12.5px] leading-relaxed text-[#a8bccd]">
          The abstract describes classifying six cancer types. Doing that with one model
          would require a single network trained across blood smear microscopy, dermoscopy,
          CT and MRI at once. Those modalities share no feature space; a model given all of
          them learns to recognise the imaging device, not the disease. Each task therefore
          has its own model, its own label set and its own metrics, and the console never
          averages them into one figure.
        </p>
      </Card>

      <Card title="Honest limitations">
        <ul className="list-inside list-disc space-y-1.5 text-[12.5px] leading-relaxed text-[#a8bccd]">
          <li><strong className="text-[#d4e4f0]">Resolution.</strong> MedMNIST images are
              pre-resized to 28&ndash;224px. Diagnostic detail a clinician would grade is
              simply not present. These are benchmark results, not imaging results.</li>
          <li><strong className="text-[#d4e4f0]">Split provenance.</strong> Official splits
              are used, but patient-level independence cannot be verified for every dataset.
              Where it cannot, the test score is stated as an upper bound.</li>
          <li><strong className="text-[#d4e4f0]">Calibration.</strong> Probabilities are raw
              softmax outputs. A displayed confidence is not a likelihood of disease.</li>
          <li><strong className="text-[#d4e4f0]">Hardware.</strong> CPU only, no GPU. This
              caps model size and input resolution.</li>
          <li><strong className="text-[#d4e4f0]">Two different classifiers.</strong> The
              in-browser biomarker network inside the 3D scene is trained on synthetic
              samples and is unrelated to the imaging models. They never share a headline
              number.</li>
          <li><strong className="text-[#d4e4f0]">No clinical validation.</strong> Nothing
              here has been tested prospectively, on real patients, or against clinicians.</li>
        </ul>
      </Card>

      <Card title="Attribution">
        <ul className="space-y-1.5 text-[12.5px] leading-relaxed text-[#a8bccd]">
          <li>Datasets: MedMNIST v2 (Yang et al., <em>Scientific Data</em> 2023),{" "}
            <a className="text-[#7fd4ff] hover:underline" target="_blank" rel="noopener noreferrer"
               href="https://doi.org/10.1038/s41597-022-01721-8">10.1038/s41597-022-01721-8</a>.
          </li>
          <li>Drug data: EMBL-EBI ChEMBL database, version 34.</li>
          <li>Literature: article metadata retrieved from PubMed, cited with DOI links.</li>
          <li>Anatomy geometry: BodyParts3D &copy; DBCLS (CC BY 4.0); female body MakeHuman (CC0).</li>
          <li>Rendering: three.js r160.</li>
        </ul>
      </Card>
    </div>
  );
}
