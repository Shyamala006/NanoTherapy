"""NanoTherapy research API.

Every endpoint reports the true state of the system. There is no mock inference
path: /analyze either runs a real checkpoint or returns 409 explaining why it
cannot. A task with no artifact on disk is never reported as trained.

Run:
    uvicorn api.main:app --reload --port 8000
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ml.predict import InvalidImage, ModelUnavailable, predict_image  # noqa: E402
from ml.registry import (  # noqa: E402
    DATA_ROOT, REPO_ROOT, STATUS_TRAINED, load_registry,
)

DISCLAIMER = (
    "Academic research prototype. Not for diagnosis, screening, treatment "
    "selection, prognosis, or clinical use."
)

app = FastAPI(
    title="NanoTherapy Research API",
    version="1.0.0",
    description=DISCLAIMER,
)

# Local development only. A deployment would pin real origins.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

V1 = "/api/v1"


@app.exception_handler(InvalidImage)
async def _bad_image(_request, exc: InvalidImage):
    return JSONResponse(status_code=422, content={"error": "invalid_image",
                                                  "detail": str(exc)})


@app.exception_handler(ModelUnavailable)
async def _no_model(_request, exc: ModelUnavailable):
    return JSONResponse(status_code=409, content={"error": "model_unavailable",
                                                  "detail": str(exc)})


@app.get(f"{V1}/health")
def health() -> dict[str, Any]:
    reg = load_registry(refresh=True)
    trained = reg.trained_tasks()
    return {
        "status": "ok",
        "disclaimer": DISCLAIMER,
        "registry_tasks": len(reg.tasks),
        "trained_models": len(trained),
        "trained_task_ids": [t.task_id for t in trained],
        "datasets_present": (DATA_ROOT / "medmnist").is_dir(),
    }


@app.get(f"{V1}/models")
def models() -> dict[str, Any]:
    """Every task with its real status. Untrained tasks are listed, not hidden."""
    reg = load_registry(refresh=True)
    out = []
    for task in reg.tasks.values():
        entry = task.to_public_dict()
        # Metrics are attached only for a task that is genuinely trained. A metrics
        # file can outlive its checkpoint (reports are reproducible and the checkpoint
        # is not committed), and publishing scores for a task with no model would let
        # the console show numbers for something it cannot actually run.
        metrics = task.load_metrics() if entry["status"] == STATUS_TRAINED else None
        if metrics:
            tm = metrics["test_metrics"]
            entry["metrics"] = {
                "accuracy": tm["accuracy"],
                "balanced_accuracy": tm["balanced_accuracy"],
                "macro_f1": tm["macro_f1"],
                "roc_auc_macro": tm.get("roc_auc_macro"),
                "expected_calibration_error": tm["expected_calibration_error"],
                "n_test_samples": tm["n_samples"],
                "worst_class": tm["worst_class"],
            }
            entry["training"] = {
                "architecture": metrics["architecture"],
                "epochs_run": metrics["epochs_run"],
                "input_size": metrics["input_size"],
                "parameters": metrics["parameters"],
                "trained_at": metrics["trained_at"],
                "pretrained_weights": metrics.get("pretrained_weights"),
                "seed": metrics["seed"],
                "split_sizes": metrics["split_sizes"],
                "total_seconds": metrics["total_seconds"],
            }
            entry["data_audit_warnings"] = metrics["data_audit"]["warnings"]
        else:
            entry["metrics"] = None
        out.append(entry)
    return {"models": out, "disclaimer": DISCLAIMER}


@app.get(f"{V1}/datasets")
def datasets() -> dict[str, Any]:
    reg = load_registry(refresh=True)
    manifest_path = DATA_ROOT / "download_manifest.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.is_file() else {}

    out = []
    for task in reg.tasks.values():
        audit_path = REPO_ROOT / "ml" / "reports" / task.task_id / "data_audit.json"
        audit = json.loads(audit_path.read_text()) if audit_path.is_file() else None
        out.append({
            "task_id": task.task_id,
            "display_name": task.display_name,
            "cancer_context": task.cancer_context,
            "modality": task.modality,
            "status": task.effective_status(),
            "source": task.to_public_dict()["source"],
            "label_semantics": task.label_semantics,
            "split_provenance": task.split_provenance,
            "known_limitations": task.known_limitations,
            "blocked_reason": task.blocked_reason or None,
            "downloaded": task.task_id in manifest,
            "download_record": manifest.get(task.task_id),
            "audit": None if audit is None else {
                "splits": {k: {"n": v["n"], "class_counts": v["class_counts"],
                               "duplicates_within_split":
                                   v["duplicate_pairs_within_split"]}
                           for k, v in audit["splits"].items()},
                "leakage": audit["leakage"],
                "warnings": audit["warnings"],
            },
        })
    return {"datasets": out, "disclaimer": DISCLAIMER}


@app.get(f"{V1}/contexts")
def contexts() -> dict[str, Any]:
    """All six cancer contexts from the abstract, each with its honest status."""
    reg = load_registry(refresh=True)
    return {"contexts": reg.context_summary(), "disclaimer": DISCLAIMER}


@app.post(f"{V1}/analyze/{{task_id}}")
async def analyze(task_id: str, file: UploadFile = File(...)) -> dict[str, Any]:
    """Run a real trained model on a real uploaded image. No mock path exists."""
    reg = load_registry(refresh=True)
    task = reg.get(task_id)
    if task is None:
        raise HTTPException(404, f"No such task: {task_id}")
    if task.effective_status() != STATUS_TRAINED:
        raise HTTPException(409, {
            "error": "model_unavailable",
            "task_id": task_id,
            "status": task.effective_status(),
            "detail": task.blocked_reason or
                      f"{task_id} has no trained checkpoint, so no inference is possible.",
            "how_to_enable": f"python -m ml.train --task {task_id}",
        })

    raw = await file.read()
    result = predict_image(task_id, raw)      # raises InvalidImage / ModelUnavailable
    return {
        "filename": file.filename,
        "content_type": file.content_type,
        "bytes": len(raw),
        "result": result.to_dict(),
    }


@app.get(f"{V1}/experiments/{{task_id}}/metrics")
def experiment_metrics(task_id: str) -> dict[str, Any]:
    reg = load_registry(refresh=True)
    task = reg.get(task_id)
    if task is None:
        raise HTTPException(404, f"No such task: {task_id}")
    metrics = task.load_metrics()
    if metrics is None:
        raise HTTPException(409, {
            "error": "no_metrics",
            "status": task.effective_status(),
            "detail": f"{task_id} has not been trained and evaluated.",
        })
    return metrics


@app.get(f"{V1}/evidence/nanomedicine")
def evidence() -> dict[str, Any]:
    path = REPO_ROOT / "evidence" / "nanomedicine_catalog.json"
    if not path.is_file():
        raise HTTPException(503, "Evidence catalogue is not present.")
    return json.loads(path.read_text(encoding="utf-8"))


@app.get(f"{V1}/simulation/config")
def simulation_config() -> dict[str, Any]:
    """Config for the 3D scene, with every animated value marked illustrative.

    The scene must not present an animated quantity as a measurement, so the
    honesty labels travel with the config rather than living only in the page.
    """
    reg = load_registry(refresh=True)
    return {
        "contexts": reg.context_summary(),
        "illustrative_fields": [
            "drug_released_pct", "tumour_viability_pct", "ligand_match_pct",
            "healthy_cells_affected",
        ],
        "illustrative_note": (
            "These values are driven by the animation timeline. They are a visual "
            "depiction of a mechanism, not measurements, predictions or outcomes."),
        "mechanism_caveat": (
            "Passive tumour accumulation via the EPR effect is robust in mouse "
            "models but limited and highly heterogeneous in human tumours, which "
            "constrains the real efficacy even of approved nanomedicines."),
        "disclaimer": DISCLAIMER,
    }
