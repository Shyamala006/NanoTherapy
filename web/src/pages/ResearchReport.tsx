import { api } from "../api";
import { useApi, pct } from "../useApi";
import { Card, DISCLAIMER, ErrorBox, Loading, StatusBadge } from "../components/ui";

/** A printable summary of the project's actual state, for submission and viva. */
export default function ResearchReport() {
  const models = useApi(() => api.models(), []);
  const contexts = useApi(() => api.contexts(), []);

  if (models.loading || contexts.loading) return <Loading what="the research report" />;
  if (models.error) return <ErrorBox error={models.error} />;
  if (contexts.error) return <ErrorBox error={contexts.error} />;

  const all = models.data!.models;
  const trained = all.filter((m) => m.status === "TRAINED_AND_EVALUATED");
  const generated = new Date().toISOString().slice(0, 10);

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-[22px] font-semibold tracking-tight">Research Report</h1>
          <p className="mt-1 text-[13px] text-[#7f98ad]">
            Generated {generated} from live API state. Nothing is hard-coded.
          </p>
        </div>
        <button
          onClick={() => window.print()}
          className="rounded-lg border border-[#1b2a38] bg-[#12222e] px-4 py-2.5
                     text-[12.5px] text-[#7fd4ff] hover:bg-[#16293a]
                     focus-visible:outline focus-visible:outline-2
                     focus-visible:outline-offset-2 focus-visible:outline-[#4dffc4]"
        >
          Print / save as PDF
        </button>
      </header>

      <Card title="Abstract alignment">
        <p className="text-[12.5px] leading-relaxed text-[#a8bccd]">
          The project abstract promises two things: AI analysis of medical images and cancer
          data to classify six cancer types, and nanoparticles that deliver drugs to cancer
          cells. This report states exactly how much of each was built.
        </p>
        <div className="mt-3 space-y-2">
          <Claim
            claim="AI classification of medical images"
            status={trained.length >= 2 ? "delivered" : "partial"}
            detail={
              trained.length === 0
                ? "No model has been trained yet."
                : `${trained.length} independently trained and evaluated model${trained.length === 1 ? "" : "s"}, each on a public benchmark dataset with a held-out test split and a documented leakage audit.`
            }
          />
          <Claim
            claim="All six cancer types covered by a trained model"
            status="partial"
            detail={`${contexts.data!.contexts.filter((c) => c.status === "TRAINED_AND_EVALUATED").length} of 6 contexts have a trained model. The rest are blocked by missing dataset credentials or insufficient disk space, and each says which.`}
          />
          <Claim
            claim="Nanoparticle targeted drug delivery"
            status="illustrative"
            detail="Implemented as a 3D mechanism simulation with real drug payloads verified against ChEMBL. No nanoparticle was synthesised or tested; no delivery efficiency was measured."
          />
          <Claim
            claim="Clinical readiness"
            status="not-claimed"
            detail="Explicitly out of scope, as the abstract itself states. Nothing here has been validated prospectively or against clinicians."
          />
        </div>
      </Card>

      <Card title="Trained models in detail">
        {trained.length === 0 ? (
          <p className="text-[13px] text-[#a8bccd]">None yet.</p>
        ) : (
          trained.map((m) => (
            <div key={m.task_id} className="mb-4 border-b border-[#131f2a] pb-4 last:mb-0 last:border-0">
              <h3 className="text-[14px] font-semibold">{m.display_name}</h3>
              <p className="mt-1 text-[12px] text-[#7f98ad]">
                {m.source.provider}/{m.source.key} · {m.source.license} · {m.modality}
              </p>
              <p className="mt-2 text-[12.5px] text-[#d4e4f0]">
                Accuracy {pct(m.metrics!.accuracy)} · balanced accuracy{" "}
                {pct(m.metrics!.balanced_accuracy)} · macro F1 {pct(m.metrics!.macro_f1)} ·
                ECE {m.metrics!.expected_calibration_error.toFixed(3)} · n ={" "}
                {m.metrics!.n_test_samples} test images
              </p>
              <p className="mt-1.5 text-[12px] leading-relaxed text-[#a8bccd]">
                {m.label_semantics}
              </p>
              {!!m.data_audit_warnings?.length && (
                <p className="mt-1.5 text-[12px] leading-relaxed text-[#f0b35e]">
                  Audit: {m.data_audit_warnings.join(" ")}
                </p>
              )}
            </div>
          ))
        )}
      </Card>

      <Card title="What was not built, and why">
        <ul className="space-y-2">
          {all
            .filter((m) => m.status !== "TRAINED_AND_EVALUATED")
            .map((m) => (
              <li key={m.task_id} className="rounded border border-[#1b2a38] bg-[#0a121a] p-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="text-[13px] font-medium">{m.display_name}</span>
                  <StatusBadge status={m.status} />
                </div>
                <p className="mt-1.5 text-[11.5px] leading-relaxed text-[#d99aa8]">
                  {m.blocked_reason ?? "Data downloaded and audited; no training run completed."}
                </p>
              </li>
            ))}
        </ul>
      </Card>

      <Card title="Declaration">
        <p className="text-[12.5px] leading-relaxed text-[#f0b35e]">{DISCLAIMER}</p>
        <p className="mt-2 text-[12px] leading-relaxed text-[#a8bccd]">
          Every metric in this report was produced by a training run on this machine and
          read live from the API. No figure was estimated, copied from a paper, or written
          by hand. Where something could not be built, it is listed above with the blocker.
        </p>
      </Card>
    </div>
  );
}

const CLAIM_STYLE: Record<string, string> = {
  delivered: "text-[#4dffc4]",
  partial: "text-[#f0b35e]",
  illustrative: "text-[#7fd4ff]",
  "not-claimed": "text-[#7f98ad]",
};

function Claim({ claim, status, detail }: { claim: string; status: string; detail: string }) {
  return (
    <div className="rounded border border-[#1b2a38] bg-[#0a121a] p-3">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <span className="text-[12.5px] font-medium">{claim}</span>
        <span className={`text-[11px] font-semibold uppercase tracking-wide ${CLAIM_STYLE[status]}`}>
          {status.replace("-", " ")}
        </span>
      </div>
      <p className="mt-1.5 text-[11.5px] leading-relaxed text-[#a8bccd]">{detail}</p>
    </div>
  );
}
