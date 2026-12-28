import { api } from "../api";
import { useApi } from "../useApi";
import { Card, ErrorBox, IllustrativeNote, Loading } from "../components/ui";

export default function NanomedicineExplorer() {
  const { data, error, loading } = useApi(() => api.evidence(), []);
  if (loading) return <Loading what="the evidence catalogue" />;
  if (error) return <ErrorBox error={error} />;

  const cat = data!;

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-[22px] font-semibold tracking-tight">Nanomedicine Evidence Explorer</h1>
        <p className="mt-1 max-w-3xl text-[13px] leading-relaxed text-[#7f98ad]">
          A literature reference on cancer nanomedicine. Every claim carries its source.
        </p>
      </header>

      <IllustrativeNote>
        <strong className="font-semibold">This is a library, not a treatment recommender.</strong>{" "}
        {cat.not_a_recommender.rule} {cat.not_a_recommender.why}
      </IllustrativeNote>

      <Card
        title={cat.foundational_caveat.title}
        subtitle="The single most important caveat on this whole project."
      >
        <p className="text-[12.5px] leading-relaxed text-[#a8bccd]">
          {cat.foundational_caveat.detail}
        </p>
        <p className="mt-3 rounded border border-[#4a3415] bg-[#2a1b08]/50 px-3 py-2
                      text-[12px] leading-relaxed text-[#d8c09a]">
          <strong className="font-medium text-[#f0b35e]">Why it matters here:</strong>{" "}
          {cat.foundational_caveat.why_it_matters_here}
        </p>
        <Sources sources={cat.foundational_caveat.sources} />
      </Card>

      {cat.entries.map((e: any) => (
        <Card key={e.id} title={e.name} subtitle={e.platform}>
          <dl className="grid gap-x-6 gap-y-1.5 text-[12px] sm:grid-cols-2">
            {[
              ["Payload", e.payload],
              ["Targeting", e.targeting_mechanism],
              ["Regulatory status", e.regulatory_status],
              ["Evidence level", e.evidence_level],
            ].map(([k, v]) => (
              <div key={k as string}>
                <dt className="text-[10.5px] uppercase tracking-wide text-[#7f98ad]">{k}</dt>
                <dd className="mt-0.5 leading-relaxed text-[#d4e4f0]">{v as string}</dd>
              </div>
            ))}
          </dl>

          <h3 className="mt-4 text-[11px] font-semibold uppercase tracking-wide text-[#7f98ad]">
            What the trials show
          </h3>
          <p className="mt-1.5 text-[12.5px] leading-relaxed text-[#a8bccd]">
            {e.what_the_trials_show}
          </p>

          <h3 className="mt-3 text-[11px] font-semibold uppercase tracking-wide text-[#4dffc4]">
            Honest reading
          </h3>
          <p className="mt-1.5 text-[12.5px] leading-relaxed text-[#a8bccd]">{e.honest_reading}</p>

          <Sources sources={e.sources} />
        </Card>
      ))}

      <Card title="Payloads referenced by the 3D simulation" subtitle={cat.payload_reference.note}>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-[12px]">
            <thead className="text-[10.5px] uppercase tracking-wide text-[#7f98ad]">
              <tr className="border-b border-[#1b2a38]">
                <th className="py-2 pr-4 font-medium">Drug</th>
                <th className="py-2 pr-4 font-medium">Mechanism</th>
                <th className="py-2 pr-4 font-medium">First approval</th>
                <th className="py-2 pr-4 font-medium">ATC</th>
                <th className="py-2 pr-4 font-medium">ChEMBL</th>
              </tr>
            </thead>
            <tbody>
              {cat.payload_reference.drugs.map((d: any) => (
                <tr key={d.chembl} className="border-b border-[#131f2a]">
                  <td className="py-2 pr-4 font-medium">{d.name}</td>
                  <td className="py-2 pr-4 text-[#a8bccd]">{d.moa}</td>
                  <td className="py-2 pr-4 tabular-nums">{d.first_approval}</td>
                  <td className="py-2 pr-4 font-mono text-[11px] text-[#7f98ad]">{d.atc}</td>
                  <td className="py-2 pr-4">
                    <a
                      className="font-mono text-[11px] text-[#7fd4ff] hover:underline"
                      target="_blank"
                      rel="noopener noreferrer"
                      href={`https://www.ebi.ac.uk/chembl/compound_report_card/${d.chembl}/`}
                    >
                      {d.chembl}
                    </a>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      <Card title="Attribution">
        <p className="text-[12px] leading-relaxed text-[#a8bccd]">{cat.attribution.literature}</p>
        <p className="mt-1.5 text-[12px] leading-relaxed text-[#a8bccd]">{cat.attribution.chemistry}</p>
        <ul className="mt-2 space-y-1 text-[12px]">
          {cat.attribution.further_reading.map((f: any) => (
            <li key={f.url}>
              <a className="text-[#7fd4ff] hover:underline" target="_blank"
                 rel="noopener noreferrer" href={f.url}>{f.name}</a>
            </li>
          ))}
        </ul>
      </Card>
    </div>
  );
}

function Sources({ sources }: { sources: any[] }) {
  if (!sources?.length) return null;
  return (
    <>
      <h3 className="mt-4 text-[11px] font-semibold uppercase tracking-wide text-[#7f98ad]">
        Sources (retrieved from PubMed)
      </h3>
      <ul className="mt-2 space-y-1.5 text-[11.5px] leading-relaxed">
        {sources.map((s) => (
          <li key={s.pmid} className="text-[#a8bccd]">
            {s.citation}{" "}
            <a className="text-[#7fd4ff] hover:underline" target="_blank"
               rel="noopener noreferrer" href={s.doi_url}>
              DOI: {s.doi}
            </a>
          </li>
        ))}
      </ul>
    </>
  );
}
