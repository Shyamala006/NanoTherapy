import { api } from "../api";
import { useApi } from "../useApi";
import { Card, ErrorBox, Loading, StatusBadge } from "../components/ui";

export default function DatasetObservatory() {
  const { data, error, loading } = useApi(() => api.datasets(), []);
  if (loading) return <Loading what="dataset records" />;
  if (error) return <ErrorBox error={error} />;

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-[22px] font-semibold tracking-tight">Dataset Observatory</h1>
        <p className="mt-1 max-w-3xl text-[13px] leading-relaxed text-[#7f98ad]">
          Provenance, licensing, class balance and measured cross-split leakage for every
          dataset in the registry. Leakage numbers come from a perceptual hash comparison
          run before training, not from an assumption that the official split is clean.
        </p>
      </header>

      {data!.datasets.map((d: any) => (
        <Card
          key={d.task_id}
          title={d.display_name}
          subtitle={`${d.modality} · ${d.cancer_context}`}
          right={<StatusBadge status={d.status} />}
        >
          <dl className="grid gap-x-6 gap-y-1.5 text-[12px] sm:grid-cols-2">
            <div className="flex justify-between gap-3">
              <dt className="text-[#7f98ad]">Provider</dt>
              <dd className="text-right">{d.source.provider}</dd>
            </div>
            <div className="flex justify-between gap-3">
              <dt className="text-[#7f98ad]">License</dt>
              <dd className="text-right">{d.source.license ?? "see dataset page"}</dd>
            </div>
            <div className="flex justify-between gap-3">
              <dt className="text-[#7f98ad]">Dataset key</dt>
              <dd className="text-right font-mono text-[11px]">{d.source.key}</dd>
            </div>
            <div className="flex justify-between gap-3">
              <dt className="text-[#7f98ad]">Downloaded here</dt>
              <dd className={`text-right ${d.downloaded ? "text-[#4dffc4]" : "text-[#ff6b8a]"}`}>
                {d.downloaded ? "yes" : "no"}
              </dd>
            </div>
          </dl>

          {d.blocked_reason && (
            <p className="mt-3 rounded border border-[#4a1d28] bg-[#2a0f16]/60 px-3 py-2
                          text-[11.5px] leading-relaxed text-[#d99aa8]">
              {d.blocked_reason}
            </p>
          )}

          {d.audit && (
            <>
              <h3 className="mt-4 text-[12px] font-semibold uppercase tracking-wide text-[#7f98ad]">
                Measured splits
              </h3>
              <div className="mt-2 overflow-x-auto">
                <table className="w-full text-left text-[11.5px]">
                  <thead className="text-[10.5px] uppercase tracking-wide text-[#7f98ad]">
                    <tr className="border-b border-[#1b2a38]">
                      <th className="py-1.5 pr-4 font-medium">Split</th>
                      <th className="py-1.5 pr-4 font-medium">Images</th>
                      <th className="py-1.5 pr-4 font-medium">Duplicates inside split</th>
                    </tr>
                  </thead>
                  <tbody>
                    {Object.entries<any>(d.audit.splits).map(([name, s]) => (
                      <tr key={name} className="border-b border-[#131f2a]">
                        <td className="py-1.5 pr-4">{name}</td>
                        <td className="py-1.5 pr-4 tabular-nums">{s.n.toLocaleString()}</td>
                        <td className="py-1.5 pr-4 tabular-nums">{s.duplicates_within_split}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <h3 className="mt-4 text-[12px] font-semibold uppercase tracking-wide text-[#7f98ad]">
                Cross-split leakage
              </h3>
              <ul className="mt-2 space-y-1.5 text-[11.5px]">
                {Object.entries<any>(d.audit.leakage).map(([pair, r]) => (
                  <li key={pair} className="rounded border border-[#1b2a38] bg-[#0a121a] px-3 py-2">
                    <span className="font-mono text-[11px] text-[#7fd4ff]">{pair}</span>
                    <span className="ml-2 text-[#a8bccd]">
                      {r.exact_matches} exact ({r.exact_pct}%)
                      {r.near_matches != null
                        ? `, ${r.near_matches} near-duplicate (${r.near_pct}%) within ${r.near_threshold_bits} bits`
                        : `, near-duplicate scan skipped: ${r.near_skipped_reason}`}
                    </span>
                  </li>
                ))}
              </ul>

              {!!d.audit.warnings.length && (
                <ul className="mt-3 space-y-1.5">
                  {d.audit.warnings.map((w: string, i: number) => (
                    <li
                      key={i}
                      className="rounded border border-[#4a3415] bg-[#2a1b08]/50 px-3 py-2
                                 text-[11.5px] leading-relaxed text-[#d8c09a]"
                    >
                      {w}
                    </li>
                  ))}
                </ul>
              )}
            </>
          )}

          <details className="mt-4">
            <summary className="cursor-pointer text-[12px] text-[#7fd4ff] hover:underline">
              What the labels mean, and what to distrust
            </summary>
            <p className="mt-2 text-[12px] leading-relaxed text-[#a8bccd]">{d.label_semantics}</p>
            {d.split_provenance && (
              <p className="mt-2 text-[12px] leading-relaxed text-[#a8bccd]">
                <strong className="font-medium text-[#d4e4f0]">Split provenance:</strong>{" "}
                {d.split_provenance}
              </p>
            )}
            <ul className="mt-2 list-inside list-disc space-y-1 text-[12px] text-[#a8bccd]">
              {d.known_limitations.map((l: string, i: number) => <li key={i}>{l}</li>)}
            </ul>
            {d.source.homepage && (
              <p className="mt-2 text-[12px]">
                <a href={d.source.homepage} target="_blank" rel="noopener noreferrer"
                   className="text-[#7fd4ff] hover:underline">Dataset homepage</a>
                {d.source.paper && (
                  <>
                    {" · "}
                    <a href={`https://doi.org/${d.source.paper}`} target="_blank" rel="noopener noreferrer"
                       className="text-[#7fd4ff] hover:underline">Benchmark paper</a>
                  </>
                )}
                {d.source.upstream_paper && (
                  <>
                    {" · "}
                    <a href={`https://doi.org/${d.source.upstream_paper}`} target="_blank" rel="noopener noreferrer"
                       className="text-[#7fd4ff] hover:underline">Original data paper</a>
                  </>
                )}
              </p>
            )}
          </details>
        </Card>
      ))}
    </div>
  );
}
