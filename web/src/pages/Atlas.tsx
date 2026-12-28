import { Link } from "react-router-dom";
import { api } from "../api";
import { useApi, pct } from "../useApi";
import { Card, ErrorBox, Loading, StatusBadge } from "../components/ui";

/** Background the abstract requires for each context, kept separate from model output. */
const CONTEXT_NOTES: Record<string, { biology: string; imaging: string }> = {
  blood: {
    biology: "Leukaemias and lymphomas arise in blood-forming tissue. Diagnosis rests on blast percentage across a whole smear plus flow cytometry, cytogenetics and molecular markers.",
    imaging: "Peripheral blood smear microscopy identifies cell morphology. It is one input among several, never a diagnosis on its own.",
  },
  lung: {
    biology: "Non-small-cell lung cancer includes adenocarcinoma and squamous cell carcinoma, which differ in treatment and molecular profile.",
    imaging: "Histopathology of resected or biopsied tissue distinguishes subtypes. CT screening finds nodules but cannot subtype them.",
  },
  skin: {
    biology: "Melanoma is the dangerous minority among pigmented lesions. Most dermoscopic findings are benign nevi.",
    imaging: "Dermoscopy grades pigment network, streaks and regression structures. Resolution matters enormously.",
  },
  brain: {
    biology: "Glioma, meningioma and pituitary adenoma are different diseases. Meningioma and pituitary adenoma are frequently benign.",
    imaging: "Multi-sequence MRI is standard. Grading still needs histology.",
  },
  liver: {
    biology: "Hepatocellular carcinoma usually arises in a cirrhotic liver. AFP is a weak discriminator on its own.",
    imaging: "Multiphase contrast CT or MRI shows characteristic arterial enhancement and washout.",
  },
  bone: {
    biology: "Osteosarcoma is rare and chiefly affects adolescents. Treatment response is assessed by necrosis fraction after chemotherapy.",
    imaging: "Radiographs raise suspicion; MRI stages extent; histopathology of tiles assesses response.",
  },
};

export default function Atlas() {
  const contexts = useApi(() => api.contexts(), []);
  const models = useApi(() => api.models(), []);

  if (contexts.loading || models.loading) return <Loading what="the research atlas" />;
  if (contexts.error) return <ErrorBox error={contexts.error} />;
  if (models.error) return <ErrorBox error={models.error} />;

  const byId = new Map(models.data!.models.map((m) => [m.task_id, m]));

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-[22px] font-semibold tracking-tight">Multi-Cancer Research Atlas</h1>
        <p className="mt-1 max-w-3xl text-[13px] leading-relaxed text-[#7f98ad]">
          The six cancer contexts named in the project abstract. Each shows the clinical
          background, the imaging modality that applies, and whether a model exists here.
          A context with no model says so plainly.
        </p>
      </header>

      {contexts.data!.contexts.map((c) => {
        const model = c.primary_task ? byId.get(c.primary_task) : undefined;
        const notes = CONTEXT_NOTES[c.context];
        return (
          <Card key={c.context} title={c.label} right={<StatusBadge status={c.status} />}>
            {notes && (
              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <h3 className="text-[11px] font-semibold uppercase tracking-wide text-[#7f98ad]">
                    Disease background
                  </h3>
                  <p className="mt-1.5 text-[12.5px] leading-relaxed text-[#a8bccd]">
                    {notes.biology}
                  </p>
                </div>
                <div>
                  <h3 className="text-[11px] font-semibold uppercase tracking-wide text-[#7f98ad]">
                    Imaging in practice
                  </h3>
                  <p className="mt-1.5 text-[12.5px] leading-relaxed text-[#a8bccd]">
                    {notes.imaging}
                  </p>
                </div>
              </div>
            )}

            <div className="mt-4 rounded-lg border border-[#1b2a38] bg-[#0a121a] p-3">
              <h3 className="text-[11px] font-semibold uppercase tracking-wide text-[#7f98ad]">
                What exists in this project
              </h3>
              {model && model.status === "TRAINED_AND_EVALUATED" ? (
                <p className="mt-1.5 text-[12.5px] leading-relaxed text-[#a8bccd]">
                  <Link to="/models" className="text-[#7fd4ff] hover:underline">
                    {model.display_name}
                  </Link>{" "}
                  — {pct(model.metrics?.accuracy)} accuracy, {pct(model.metrics?.macro_f1)} macro
                  F1 on {model.metrics?.n_test_samples} held-out images.{" "}
                  {model.label_semantics}
                </p>
              ) : (
                <p className="mt-1.5 text-[12.5px] leading-relaxed text-[#d99aa8]">
                  No trained model.{" "}
                  {model?.blocked_reason ?? "Data is present but training has not been run."}
                </p>
              )}
            </div>
          </Card>
        );
      })}
    </div>
  );
}
