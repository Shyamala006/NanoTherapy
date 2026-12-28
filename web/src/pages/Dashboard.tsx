import { Link } from "react-router-dom";
import { api } from "../api";
import { useApi, pct } from "../useApi";
import { Card, ErrorBox, Loading, Stat, StatusBadge } from "../components/ui";

export default function Dashboard() {
  const models = useApi(() => api.models(), []);
  const contexts = useApi(() => api.contexts(), []);

  if (models.loading || contexts.loading) return <Loading what="the research console" />;
  if (models.error) return <ErrorBox error={models.error} />;
  if (contexts.error) return <ErrorBox error={contexts.error} />;

  const all = models.data!.models;
  const trained = all.filter((m) => m.status === "TRAINED_AND_EVALUATED");
  const blocked = all.filter((m) => m.status === "UNAVAILABLE");

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-[22px] font-semibold tracking-tight">Research Dashboard</h1>
        <p className="mt-1 max-w-2xl text-[13px] leading-relaxed text-[#7f98ad]">
          AI-Based Nanomedicine for Multi-Cancer Diagnosis and Targeted Therapy. This
          console reports only what has actually been trained and measured on this
          machine. Nothing below is simulated or placeholder.
        </p>
      </header>

      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Stat
          label="Trained models"
          value={String(trained.length)}
          hint={`of ${all.length} registry tasks`}
        />
        <Stat
          label="Blocked tasks"
          value={String(blocked.length)}
          hint="credentials or disk space"
        />
        <Stat
          label="Cancer contexts"
          value={`${contexts.data!.contexts.filter((c) => c.status === "TRAINED_AND_EVALUATED").length}/6`}
          hint="with a trained model"
        />
        <Stat
          label="Compute"
          value="CPU only"
          hint="no GPU on this machine"
        />
      </div>

      <Card
        title="Trained models"
        subtitle="Each row is a real checkpoint with metrics measured on a held-out test split."
      >
        {trained.length === 0 ? (
          <p className="text-[13px] text-[#7f98ad]">
            No model has finished training yet. Run{" "}
            <code className="rounded bg-black/40 px-1">
              python -m ml.train --task blood_cell_bloodmnist
            </code>
            .
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-[12.5px]">
              <thead className="text-[11px] uppercase tracking-wide text-[#7f98ad]">
                <tr className="border-b border-[#1b2a38]">
                  <th className="py-2 pr-4 font-medium">Task</th>
                  <th className="py-2 pr-4 font-medium">Modality</th>
                  <th className="py-2 pr-4 font-medium">Accuracy</th>
                  <th className="py-2 pr-4 font-medium">Macro F1</th>
                  <th className="py-2 pr-4 font-medium">Weakest class</th>
                </tr>
              </thead>
              <tbody>
                {trained.map((m) => (
                  <tr key={m.task_id} className="border-b border-[#131f2a]">
                    <td className="py-2.5 pr-4">
                      <Link
                        to="/models"
                        className="font-medium text-[#7fd4ff] hover:underline"
                      >
                        {m.display_name}
                      </Link>
                    </td>
                    <td className="py-2.5 pr-4 text-[#7f98ad]">{m.modality}</td>
                    <td className="py-2.5 pr-4 tabular-nums">{pct(m.metrics?.accuracy)}</td>
                    <td className="py-2.5 pr-4 tabular-nums">{pct(m.metrics?.macro_f1)}</td>
                    <td className="py-2.5 pr-4 text-[#f0b35e]">
                      {m.metrics?.worst_class
                        ? `${m.metrics.worst_class.label} (${pct(m.metrics.worst_class.recall, 0)} recall)`
                        : "—"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      <Card
        title="All six cancer contexts"
        subtitle="The abstract promises six. Each appears here with its real status rather than being quietly dropped."
      >
        <ul className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
          {contexts.data!.contexts.map((c) => (
            <li
              key={c.context}
              className="rounded-lg border border-[#1b2a38] bg-[#0a121a] p-3"
            >
              <div className="flex items-center justify-between gap-2">
                <span className="text-[13.5px] font-medium">{c.label}</span>
                <StatusBadge status={c.status} />
              </div>
              {c.modality && (
                <p className="mt-1.5 text-[11.5px] text-[#7f98ad]">{c.modality}</p>
              )}
              {c.blocked_reason && (
                <p className="mt-1.5 text-[11.5px] leading-relaxed text-[#d99aa8]">
                  {c.blocked_reason}
                </p>
              )}
            </li>
          ))}
        </ul>
      </Card>

      <Card title="What this project does not do">
        <ul className="space-y-1.5 text-[12.5px] leading-relaxed text-[#a8bccd]">
          <li>
            It does not diagnose. Every model is trained on a public benchmark dataset
            and evaluated on that benchmark's own test split.
          </li>
          <li>
            It does not combine the tasks into one number. The modalities are different
            (blood smears, dermoscopy, CT) and averaging them would be meaningless.
          </li>
          <li>
            It does not recommend treatment. A predicted class never selects a drug.
          </li>
          <li>
            The 3D simulation shows a mechanism. Its on-screen values come from the
            animation timeline, not from measurement.
          </li>
        </ul>
      </Card>
    </div>
  );
}
