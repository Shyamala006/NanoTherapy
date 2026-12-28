import { api } from "../api";
import { useApi } from "../useApi";
import { Card, ErrorBox, IllustrativeNote, Loading } from "../components/ui";

export default function Simulation() {
  const { data, error, loading } = useApi(() => api.simulationConfig(), []);

  return (
    <div className="space-y-5">
      <header>
        <h1 className="text-[22px] font-semibold tracking-tight">3D Targeted Delivery Simulation</h1>
        <p className="mt-1 max-w-3xl text-[13px] leading-relaxed text-[#7f98ad]">
          A mechanism illustration: a carbon nanotube carrier travelling the bloodstream,
          binding a receptor and releasing its payload. It is an animation, not a
          measurement, and not an output of any model on this site.
        </p>
      </header>

      {loading && <Loading what="simulation metadata" />}
      {error && <ErrorBox error={error} />}

      {data && (
        <IllustrativeNote>
          <strong className="font-semibold">Everything numeric in the scene is drawn, not measured.</strong>{" "}
          {data.illustrative_note} {data.mechanism_caveat}
        </IllustrativeNote>
      )}

      <Card>
        <iframe
          src="/simulation.html"
          title="NanoTherapy 3D targeted drug delivery simulation"
          className="h-[78vh] min-h-[520px] w-full rounded-lg border border-[#1b2a38] bg-black"
          allow="fullscreen"
        />
        <p className="mt-2 text-[11.5px] text-[#7f98ad]">
          The scene renders with WebGL and loads a 7.6 MB anatomy model from a CDN, so the
          first load takes a moment. Anatomy: BodyParts3D &copy; DBCLS, CC BY 4.0.
        </p>
      </Card>

      <Card title="Where the simulation is honest, and where it idealises">
        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <h3 className="text-[11px] font-semibold uppercase tracking-wide text-[#4dffc4]">
              Grounded in sources
            </h3>
            <ul className="mt-2 list-inside list-disc space-y-1 text-[12.5px] leading-relaxed text-[#a8bccd]">
              <li>Drug payloads and mechanisms are real, verified against ChEMBL v34.</li>
              <li>The biomarker panel is anchored to published study values with DOI links.</li>
              <li>The in-browser classifier does real gradient descent on a held-out split.</li>
              <li>Anatomy geometry comes from a licensed human anatomy dataset.</li>
            </ul>
          </div>
          <div>
            <h3 className="text-[11px] font-semibold uppercase tracking-wide text-[#f0b35e]">
              Idealised for teaching
            </h3>
            <ul className="mt-2 list-inside list-disc space-y-1 text-[12.5px] leading-relaxed text-[#a8bccd]">
              <li>The carrier reaches its target reliably. Real passive targeting does not.</li>
              <li>Bystander cells are drawn as unbound; selectivity is depicted, not demonstrated.</li>
              <li>The in-browser classifier trains on synthetic samples, not patient data.</li>
              <li>Timings, scale and particle counts are chosen to be legible, not accurate.</li>
            </ul>
          </div>
        </div>
      </Card>
    </div>
  );
}
