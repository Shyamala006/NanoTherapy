/** Typed client for the research API. Every shape mirrors what the backend sends. */

export type Status =
  | "TRAINED_AND_EVALUATED"
  | "DATA_AVAILABLE_NOT_TRAINED"
  | "EDUCATIONAL_ONLY"
  | "UNAVAILABLE";

export interface Metrics {
  accuracy: number;
  balanced_accuracy: number;
  macro_f1: number;
  roc_auc_macro: number | null;
  expected_calibration_error: number;
  n_test_samples: number;
  worst_class: { label: string; recall: number; precision: number; f1: number; support: number };
}

export interface Training {
  architecture: string;
  epochs_run: number;
  input_size: number;
  parameters: number;
  trained_at: string;
  pretrained_weights: string | null;
  seed: number;
  split_sizes: Record<string, number>;
  total_seconds: number;
}

export interface Model {
  task_id: string;
  display_name: string;
  cancer_context: string;
  modality: string;
  status: Status;
  blocked_reason: string | null;
  num_classes: number;
  labels: string[];
  label_semantics: string;
  split_provenance: string;
  known_limitations: string[];
  source: {
    provider: string; key: string; license: string | null;
    homepage: string | null; paper: string | null;
    upstream_paper: string | null; requires_account: boolean;
  };
  metrics: Metrics | null;
  training?: Training;
  data_audit_warnings?: string[];
}

export interface ContextRow {
  context: string;
  label: string;
  primary_task: string | null;
  status: Status;
  modality: string | null;
  blocked_reason: string | null;
}

export interface Prediction {
  task_id: string;
  display_name: string;
  modality: string;
  predicted_label: string;
  predicted_index: number;
  probabilities: Record<string, number>;
  confidence: number;
  confidence_margin: number;
  low_confidence: boolean;
  caveats: string[];
  model: Record<string, unknown>;
  // null whenever Grad-CAM could not run; the prediction is still valid.
  saliency: {
    overlay_png: string;
    source_grid: string;
    method: string;
    caveat: string;
  } | null;
  disclaimer: string;
}

const BASE = "/api/v1";

async function get<T>(path: string): Promise<T> {
  const r = await fetch(`${BASE}${path}`);
  if (!r.ok) throw new Error(`${path} returned ${r.status}`);
  return r.json();
}

export const api = {
  health: () => get<{ status: string; trained_models: number; trained_task_ids: string[] }>("/health"),
  models: () => get<{ models: Model[] }>("/models"),
  datasets: () => get<{ datasets: any[] }>("/datasets"),
  contexts: () => get<{ contexts: ContextRow[] }>("/contexts"),
  metrics: (id: string) => get<any>(`/experiments/${id}/metrics`),
  evidence: () => get<any>("/evidence/nanomedicine"),
  simulationConfig: () => get<any>("/simulation/config"),

  /** Real upload to a real checkpoint. A 409 means no model exists for that task. */
  async analyze(taskId: string, file: File): Promise<{ result: Prediction }> {
    const body = new FormData();
    body.append("file", file);
    const r = await fetch(`${BASE}/analyze/${taskId}`, { method: "POST", body });
    const json = await r.json().catch(() => ({ detail: "Unreadable response" }));
    if (!r.ok) {
      const d = json?.detail;
      throw new Error(typeof d === "string" ? d : d?.detail ?? `Analysis failed (${r.status})`);
    }
    return json;
  },
};
