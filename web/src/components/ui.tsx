import type { ReactNode } from "react";
import type { Status } from "../api";

/** The disclosure the specification requires on every screen. */
export const DISCLAIMER =
  "Academic research prototype. Not for diagnosis, screening, treatment selection, prognosis, or clinical use.";

export function DisclaimerBar() {
  return (
    <div
      role="note"
      className="bg-[#2a1b08] border-b border-[#4a3415] px-4 py-2 text-[12px]
                 leading-snug text-[#f0b35e] text-center"
    >
      <strong className="font-semibold">Academic research prototype.</strong>{" "}
      Not for diagnosis, screening, treatment selection, prognosis, or clinical use.
    </div>
  );
}

const STATUS_STYLE: Record<Status, { label: string; cls: string }> = {
  TRAINED_AND_EVALUATED: {
    label: "Trained & evaluated",
    cls: "bg-[#07301f] text-[#4dffc4] border-[#13553a]",
  },
  DATA_AVAILABLE_NOT_TRAINED: {
    label: "Data ready, not trained",
    cls: "bg-[#2a2208] text-[#f0b35e] border-[#4a3c15]",
  },
  EDUCATIONAL_ONLY: {
    label: "Educational only",
    cls: "bg-[#10212e] text-[#7fd4ff] border-[#1d3a4a]",
  },
  UNAVAILABLE: {
    label: "Unavailable",
    cls: "bg-[#2a0f16] text-[#ff6b8a] border-[#4a1d28]",
  },
};

export function StatusBadge({ status }: { status: Status }) {
  const s = STATUS_STYLE[status] ?? STATUS_STYLE.UNAVAILABLE;
  return (
    <span
      className={`inline-block rounded border px-2 py-[3px] text-[10.5px]
                  font-medium uppercase tracking-wide whitespace-nowrap ${s.cls}`}
    >
      {s.label}
    </span>
  );
}

export function Card({
  title, subtitle, children, right,
}: {
  title?: string; subtitle?: string; children: ReactNode; right?: ReactNode;
}) {
  return (
    <section className="rounded-xl border border-[#1b2a38] bg-[#0d1620] p-5">
      {(title || right) && (
        <header className="mb-3 flex items-start justify-between gap-3">
          <div>
            {title && <h2 className="text-[15px] font-semibold">{title}</h2>}
            {subtitle && (
              <p className="mt-1 text-[12.5px] leading-relaxed text-[#7f98ad]">{subtitle}</p>
            )}
          </div>
          {right}
        </header>
      )}
      {children}
    </section>
  );
}

/** An amber-marked block for values that come from animation, not measurement. */
export function IllustrativeNote({ children }: { children: ReactNode }) {
  return (
    <p className="rounded border border-[#4a3415] bg-[#2a1b08]/60 px-3 py-2
                  text-[11.5px] leading-relaxed text-[#f0b35e]">
      {children}
    </p>
  );
}

export function Stat({ label, value, hint }: { label: string; value: string; hint?: string }) {
  return (
    <div className="rounded-lg border border-[#1b2a38] bg-[#0a121a] px-3 py-3">
      <div className="text-[10.5px] uppercase tracking-wide text-[#7f98ad]">{label}</div>
      <div className="mt-1 text-[19px] font-semibold tabular-nums">{value}</div>
      {hint && <div className="mt-1 text-[11px] leading-snug text-[#7f98ad]">{hint}</div>}
    </div>
  );
}

export function Loading({ what }: { what: string }) {
  return <p className="py-8 text-center text-[13px] text-[#7f98ad]">Loading {what}…</p>;
}

export function ErrorBox({ error }: { error: string }) {
  return (
    <div role="alert" className="rounded-lg border border-[#4a1d28] bg-[#2a0f16] px-4 py-3">
      <p className="text-[13px] font-medium text-[#ff6b8a]">Could not load data</p>
      <p className="mt-1 text-[12px] leading-relaxed text-[#d99aa8]">{error}</p>
      <p className="mt-2 text-[11.5px] text-[#7f98ad]">
        Is the API running? Start it with{" "}
        <code className="rounded bg-black/40 px-1">uvicorn api.main:app --port 8000</code>
      </p>
    </div>
  );
}
