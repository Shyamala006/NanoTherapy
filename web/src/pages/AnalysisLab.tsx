import { useRef, useState } from "react";
import { api, type Prediction } from "../api";
import { useApi, pct } from "../useApi";
import { Card, ErrorBox, Loading, StatusBadge } from "../components/ui";

export default function AnalysisLab() {
  const models = useApi(() => api.models(), []);
  const [taskId, setTaskId] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [result, setResult] = useState<Prediction | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  if (models.loading) return <Loading what="available models" />;
  if (models.error) return <ErrorBox error={models.error} />;

  const trained = models.data!.models.filter((m) => m.status === "TRAINED_AND_EVALUATED");
  const selected = trained.find((m) => m.task_id === taskId);

  function pick(f: File | null) {
    setFile(f);
    setResult(null);
    setErr(null);
    if (preview) URL.revokeObjectURL(preview);
    setPreview(f ? URL.createObjectURL(f) : null);
  }

  async function run() {
    if (!file || !taskId) return;
    setBusy(true);
    setErr(null);
    setResult(null);
    try {
      const r = await api.analyze(taskId, file);
      setResult(r.result);
    } catch (e) {
      setErr((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-[22px] font-semibold tracking-tight">Image Analysis Lab</h1>
        <p className="mt-1 max-w-2xl text-[13px] leading-relaxed text-[#7f98ad]">
          Upload an image and run it through a real trained checkpoint. There is no demo
          mode: if a model does not exist, this page says so instead of inventing a result.
        </p>
      </header>

      {trained.length === 0 ? (
        <Card title="No trained model is available">
          <p className="text-[13px] leading-relaxed text-[#a8bccd]">
            Nothing can be analysed until at least one task has been trained. Run{" "}
            <code className="rounded bg-black/40 px-1">
              python -m ml.train --task blood_cell_bloodmnist
            </code>{" "}
            and reload.
          </p>
        </Card>
      ) : (
        <div className="grid gap-5 lg:grid-cols-2">
          <Card title="1 · Choose a research task">
            <p className="mb-3 text-[12px] leading-relaxed text-[#7f98ad]">
              A model only accepts the imaging modality it was trained on. Sending a
              dermoscopy photo to a blood-smear model produces a confident, meaningless
              answer, so the modality is stated with each option.
            </p>
            <div className="space-y-2">
              {trained.map((m) => (
                <label
                  key={m.task_id}
                  className={`flex cursor-pointer items-start gap-3 rounded-lg border p-3
                              transition-colors ${
                                taskId === m.task_id
                                  ? "border-[#13553a] bg-[#07301f]"
                                  : "border-[#1b2a38] bg-[#0a121a] hover:border-[#2a3f52]"
                              }`}
                >
                  <input
                    type="radio"
                    name="task"
                    value={m.task_id}
                    checked={taskId === m.task_id}
                    onChange={() => {
                      setTaskId(m.task_id);
                      setResult(null);
                    }}
                    className="mt-1 h-4 w-4 accent-[#4dffc4]"
                  />
                  <span className="min-w-0">
                    <span className="block text-[13.5px] font-medium">{m.display_name}</span>
                    <span className="mt-0.5 block text-[11.5px] text-[#7f98ad]">
                      {m.modality} · {m.num_classes} classes ·{" "}
                      {pct(m.metrics?.accuracy, 1)} test accuracy
                    </span>
                  </span>
                </label>
              ))}
            </div>

            {selected && (
              <div className="mt-4 rounded-lg border border-[#4a3415] bg-[#2a1b08]/50 p-3">
                <p className="text-[11px] font-semibold uppercase tracking-wide text-[#f0b35e]">
                  What these labels mean
                </p>
                <p className="mt-1.5 text-[11.5px] leading-relaxed text-[#d8c09a]">
                  {selected.label_semantics}
                </p>
              </div>
            )}
          </Card>

          <Card title="2 · Upload an image">
            <input
              ref={inputRef}
              type="file"
              accept="image/jpeg,image/png,image/tiff,image/bmp,image/webp"
              onChange={(e) => pick(e.target.files?.[0] ?? null)}
              className="block w-full cursor-pointer rounded-lg border border-[#1b2a38]
                         bg-[#0a121a] p-3 text-[12.5px] text-[#a8bccd]
                         file:mr-3 file:rounded file:border-0 file:bg-[#12222e]
                         file:px-3 file:py-1.5 file:text-[12px] file:text-[#7fd4ff]
                         focus-visible:outline focus-visible:outline-2
                         focus-visible:outline-[#4dffc4]"
            />

            {preview && (
              <img
                src={preview}
                alt="The image you uploaded, awaiting analysis"
                className="mt-3 max-h-56 rounded-lg border border-[#1b2a38] object-contain"
              />
            )}

            <button
              onClick={run}
              disabled={!file || !taskId || busy}
              className="mt-4 w-full rounded-lg border border-[#13553a] bg-[#07301f]
                         px-4 py-3 text-[13.5px] font-medium text-[#4dffc4]
                         transition-colors hover:bg-[#0a3f29]
                         disabled:cursor-not-allowed disabled:border-[#1b2a38]
                         disabled:bg-[#0a121a] disabled:text-[#5f7384]
                         focus-visible:outline focus-visible:outline-2
                         focus-visible:outline-offset-2 focus-visible:outline-[#4dffc4]"
            >
              {busy ? "Running inference…" : "Run analysis"}
            </button>
            {!taskId && (
              <p className="mt-2 text-[11.5px] text-[#7f98ad]">Choose a task first.</p>
            )}
            {taskId && !file && (
              <p className="mt-2 text-[11.5px] text-[#7f98ad]">Choose an image file.</p>
            )}
          </Card>
        </div>
      )}

      {err && <ErrorBox error={err} />}

      {result && (
        <Card
          title="Result"
          right={
            result.low_confidence ? (
              <StatusBadge status="DATA_AVAILABLE_NOT_TRAINED" />
            ) : undefined
          }
        >
          <div className="grid gap-5 lg:grid-cols-2">
            <div>
              <p className="text-[11px] uppercase tracking-wide text-[#7f98ad]">
                Highest-probability class
              </p>
              <p className="mt-1 text-[20px] font-semibold">{result.predicted_label}</p>
              <p className="mt-1 text-[12.5px] text-[#7f98ad]">
                {pct(result.confidence)} softmax output ·{" "}
                {pct(result.confidence_margin)} ahead of the runner-up
              </p>
              {result.low_confidence && (
                <p className="mt-3 rounded border border-[#4a3415] bg-[#2a1b08] px-3 py-2
                              text-[12px] leading-relaxed text-[#f0b35e]">
                  This prediction is weak. Treat it as undecided rather than as an answer.
                </p>
              )}

              <p className="mt-4 text-[11px] uppercase tracking-wide text-[#7f98ad]">
                All class probabilities
              </p>
              <ul className="mt-2 space-y-1.5">
                {Object.entries(result.probabilities)
                  .sort((a, b) => b[1] - a[1])
                  .map(([label, p]) => (
                    <li key={label}>
                      <div className="flex items-baseline justify-between gap-3 text-[12px]">
                        <span className="min-w-0 truncate text-[#a8bccd]">{label}</span>
                        <span className="tabular-nums text-[#7f98ad]">{pct(p)}</span>
                      </div>
                      <div
                        className="mt-1 h-1.5 overflow-hidden rounded-full bg-[#101c27]"
                        role="presentation"
                      >
                        <div
                          className="h-full rounded-full bg-[#4dffc4]"
                          style={{ width: `${Math.max(p * 100, 0.6)}%` }}
                        />
                      </div>
                    </li>
                  ))}
              </ul>
            </div>

            <div>
              <p className="text-[11px] uppercase tracking-wide text-[#7f98ad]">
                Read this before believing the number above
              </p>
              <ul className="mt-2 space-y-2">
                {result.caveats.map((c, i) => (
                  <li
                    key={i}
                    className="rounded border border-[#1b2a38] bg-[#0a121a] px-3 py-2
                               text-[11.5px] leading-relaxed text-[#a8bccd]"
                  >
                    {c}
                  </li>
                ))}
              </ul>
              <p className="mt-3 text-[11.5px] leading-relaxed text-[#f0b35e]">
                {result.disclaimer}
              </p>

              {result.saliency && (
                <div className="mt-5">
                  <p className="text-[11px] uppercase tracking-wide text-[#7f98ad]">
                    Where the gradients concentrated
                  </p>
                  <img
                    src={result.saliency.overlay_png}
                    alt={
                      `${result.saliency.method} overlay for the predicted class ` +
                      `${result.predicted_label}. Warm regions are where gradient ` +
                      `magnitude was highest. Computed at ` +
                      `${result.saliency.source_grid} and upsampled, so it shows ` +
                      `rough regions, not boundaries.`
                    }
                    className="mt-2 w-full max-w-[220px] rounded border border-[#1b2a38]"
                  />
                  <p className="mt-2 text-[11px] leading-relaxed text-[#7f98ad]">
                    {/* caveat already names the grid; don't repeat it here */}
                    {result.saliency.caveat}
                  </p>
                </div>
              )}
            </div>
          </div>
        </Card>
      )}
    </div>
  );
}
