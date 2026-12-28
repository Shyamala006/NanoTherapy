import { NavLink, Outlet } from "react-router-dom";
import { DisclaimerBar } from "./components/ui";

const NAV = [
  { to: "/", label: "Dashboard", end: true },
  { to: "/analyze", label: "Image Analysis Lab" },
  { to: "/atlas", label: "Cancer Research Atlas" },
  { to: "/models", label: "Model Comparison" },
  { to: "/datasets", label: "Dataset Observatory" },
  { to: "/nanomedicine", label: "Nanomedicine Evidence" },
  { to: "/simulation", label: "3D Simulation" },
  { to: "/report", label: "Research Report" },
  { to: "/methodology", label: "Methodology" },
];

export default function App() {
  return (
    <div className="flex min-h-full flex-col">
      <DisclaimerBar />

      <div className="flex flex-1 flex-col md:flex-row">
        <nav
          aria-label="Main"
          className="shrink-0 border-b border-[#1b2a38] bg-[#0a121a] p-4
                     md:w-64 md:border-b-0 md:border-r"
        >
          <div className="mb-5">
            <h1 className="text-[17px] font-semibold tracking-tight">NanoTherapy</h1>
            <p className="mt-0.5 text-[11.5px] leading-snug text-[#7f98ad]">
              AI-based nanomedicine research console
            </p>
          </div>

          <ul className="flex flex-wrap gap-1 md:block md:space-y-1">
            {NAV.map((n) => (
              <li key={n.to}>
                <NavLink
                  to={n.to}
                  end={n.end}
                  className={({ isActive }) =>
                    `block rounded-lg px-3 py-2.5 text-[13px] leading-tight transition-colors
                     focus-visible:outline focus-visible:outline-2
                     focus-visible:outline-offset-2 focus-visible:outline-[#4dffc4] ${
                       isActive
                         ? "bg-[#12222e] font-medium text-[#4dffc4]"
                         : "text-[#a8bccd] hover:bg-[#101c27] hover:text-[#e8f2fa]"
                     }`
                  }
                >
                  {n.label}
                </NavLink>
              </li>
            ))}
          </ul>

          <p className="mt-6 hidden text-[11px] leading-relaxed text-[#5f7384] md:block">
            Malla Reddy University · Data Science Batch 05
          </p>
        </nav>

        <main className="min-w-0 flex-1 p-5 md:p-7">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
