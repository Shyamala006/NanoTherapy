import React from "react";
import ReactDOM from "react-dom/client";
import { createHashRouter, RouterProvider } from "react-router-dom";
import "./index.css";

import App from "./App";
import Dashboard from "./pages/Dashboard";
import AnalysisLab from "./pages/AnalysisLab";
import Atlas from "./pages/Atlas";
import ModelComparison from "./pages/ModelComparison";
import DatasetObservatory from "./pages/DatasetObservatory";
import NanomedicineExplorer from "./pages/NanomedicineExplorer";
import Simulation from "./pages/Simulation";
import ResearchReport from "./pages/ResearchReport";
import Methodology from "./pages/Methodology";

// Hash routing so the built bundle opens from the filesystem without a server
// rewrite rule - it gets demonstrated on a lecture-hall laptop.
const router = createHashRouter([
  {
    path: "/",
    element: <App />,
    children: [
      { index: true, element: <Dashboard /> },
      { path: "analyze", element: <AnalysisLab /> },
      { path: "atlas", element: <Atlas /> },
      { path: "models", element: <ModelComparison /> },
      { path: "datasets", element: <DatasetObservatory /> },
      { path: "nanomedicine", element: <NanomedicineExplorer /> },
      { path: "simulation", element: <Simulation /> },
      { path: "report", element: <ResearchReport /> },
      { path: "methodology", element: <Methodology /> },
    ],
  },
]);

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <RouterProvider router={router} />
  </React.StrictMode>,
);
