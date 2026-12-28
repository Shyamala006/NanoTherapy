import { api } from "../api";
import { useApi, pct } from "../useApi";
import { Card, ErrorBox, Loading, StatusBadge } from "../components/ui";

export default function ModelComparison() {
  const { data, error, loading } = useApi(() => api.models(), []);
  if (loading) return <Loading what="model metrics" />;
  if (error) return <ErrorBox error={error} />;

  const models = data!.models;
  const trained = models.filter((m) => m.status === "TRAINED_AND_EVALUATED");

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-[22px] font-semibold tracking-tight">Model Comparison</h1>
        <p className="mt-1 max-w-3xl text-[13px] leading-relaxed text-[#7f98ad]">
          Metrics are reported per task and never averaged across tasks. These models see
          different organs, different imaging modalities and different label sets, so a
          combined "cancer detection accuracy" would be a number with no meaning.
        </p>
      </header>

      {trained.length === 0 && (
        <Card title="Nothing to compare yet">
          <p className="text-[13px] text-[#a8bccd]">
            No task has produced a checkpoint and metrics file.
          </p>
        </Card>
      )}

      {trained.map((m) => (
        <Card
          key={m.task_id}
          title={m.display_name}
          subtitle={`${m.modality} · ${m.num_classes} classes · ${m.source.provider} (${m.source.license ?? "license unstated"})`}
          right={<StatusBadge status={m.status} />}
        >
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
            {[
              ["Accuracy", pct(m.metrics!.accuracy)],
              ["Balanced accuracy", pct(m.metrics!.balanced_accuracy)],
              ["Macro F1", pct(m.metrics!.macro_f1)],
              ["ROC AUC (OvR)", m.metrics!.roc_auc_macro == null ? "n/a" : m.metrics!.roc_auc_macro.toFixed(3)],
              ["Calibration error", m.metrics!.expected_calibration_error.toFixed(3)],
            ].map(([label, value]) => (
              <div
                key={label}
                className="rounded-lg border border-[#1b2a38] bg-[#0a121a] px-3 py-2.5"
              >
                <div className="text-[10.5px] uppercase tracking-wide text-[#7f98ad]">
                  {label}
                </div>
                <div className="mt-1 text-[17px] font-semibold tabular-nums">{value}</div>
              </div>
            ))}
          </div>

          <div className="mt-4 grid gap-4 lg:grid-cols-2">
            <div>
              <h3 className="text-[12px] font-semibold uppercase tracking-wide text-[#7f98ad]">
                Training setup
              </h3>
              <dl className="mt-2 space-y-1 text-[12px]">
                {m.training &&
                  (
                    [
                      ["Architecture", m.training.architecture],
                      ["Input size", `${m.training.input_size}px`],
                      ["Trainable parameters", m.training.parameters.toLocaleString()],
                      ["Epochs run", String(m.training.epochs_run)],
                      ["Random seed", String(m.training.seed)],
                      ["Wall time", `${Math.round(m.training.total_seconds)}s on CPU`],
                      [
                        "Split sizes",
                        Object.entries(m.training.split_sizes)
                          .map(([k, v]) => `${k} ${v}`)
                          .join(" · "),
                      ],
                      ["Pretrained weights", m.training.pretrained_weights ?? "none (trained from scratch)"],
                    ] as [string, string][]
                  ).map(([k, v]) => (
                    <div key={k} className="flex justify-between gap-4">
                      <dt className="text-[#7f98ad]">{k}</dt>
                      <dd className="text-right text-[#d4e4f0]">{v}</dd>
                    </div>
                  ))}
              </dl>
            </div>

            <div>
              <h3 className="text-[12px] font-semibold uppercase tracking-wide text-[#7f98ad]">
                Weakest class
              </h3>
              <p className="mt-2 text-[12.5px] leading-relaxed text-[#f0b35e]">
                {m.metrics!.worst_class.label} — recall{" "}
                {pct(m.metrics!.worst_class.recall)}, precision{" "}
                {pct(m.metrics!.worst_class.precision)}, support{" "}
                {m.metrics!.worst_class.support} images.
              </p>
              <p className="mt-1.5 text-[11.5px] leading-relaxed text-[#7f98ad]">
                Overall accuracy hides this. On an imbalanced dataset a model can score
                well while missing most of a small class entirely.
              </p>

              {!!m.data_audit_warnings?.length && (
                <>
                  <h3 className="mt-4 text-[12px] font-semibold uppercase tracking-wide text-[#7f98ad]">
                    Data audit warnings
                  </h3>
                  <ul className="mt-2 space-y-1.5">
                    {m.data_audit_warnings.map((w, i) => (
                      <li
                        key={i}
                        className="rounded border border-[#4a3415] bg-[#2a1b08]/50 px-2.5 py-2
                                   text-[11.5px] leading-relaxed text-[#d8c09a]"
                      >
                        {w}
                      </li>
                    ))}
                  </ul>
                </>
              )}
            </div>
          </div>

          <details className="mt-4">
            <summary className="cursor-pointer text-[12px] text-[#7fd4ff] hover:underline">
              Label semantics and known limitations
            </summary>
            <p className="mt-2 text-[12px] leading-relaxed text-[#a8bccd]">
              {m.label_semantics}
            </p>
            <p className="mt-2 text-[12px] leading-relaxed text-[#a8bccd]">
              <strong className="font-medium text-[#d4e4f0]">Split provenance:</strong>{" "}
              {m.split_provenance}
            </p>
            <ul className="mt-2 list-inside list-disc space-y-1 text-[12px] text-[#a8bccd]">
              {m.known_limitations.map((l, i) => (
                <li key={i}>{l}</li>
              ))}
            </ul>
          </details>
        </Card>
      ))}

      <Card
        title="Tasks without a model"
        subtitle="Listed so the gaps are visible rather than implied by absence."
      >
        <ul className="space-y-2">
          {models
            .filter((m) => m.status !== "TRAINED_AND_EVALUATED")
            .map((m) => (
              <li
                key={m.task_id}
                className="rounded-lg border border-[#1b2a38] bg-[#0a121a] p-3"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="text-[13px] font-medium">{m.display_name}</span>
                  <StatusBadge status={m.status} />
                </div>
                <p className="mt-1.5 text-[11.5px] leading-relaxed text-[#7f98ad]">
                  {m.blocked_reason ??
                    "Data is downloaded and audited, but no training run has been completed."}
                </p>
              </li>
            ))}
        </ul>
      </Card>
    </div>
  );
}
