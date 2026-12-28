"""Single reader for data/dataset_registry.yaml.

Training, evaluation, the API and the report generator all come through here, so a
task's labels and status mean the same thing everywhere. Nothing else is allowed to
parse the YAML directly.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
REGISTRY_PATH = REPO_ROOT / "data" / "dataset_registry.yaml"
ARTIFACT_ROOT = REPO_ROOT / "ml" / "artifacts"
REPORT_ROOT = REPO_ROOT / "ml" / "reports"
DATA_ROOT = REPO_ROOT / "data" / "external"

# A model only ever sees the modality it was trained on. The API rejects anything
# else rather than returning a confident answer on the wrong kind of image.
STATUS_TRAINED = "TRAINED_AND_EVALUATED"
STATUS_READY = "DATA_AVAILABLE_NOT_TRAINED"
STATUS_EDUCATIONAL = "EDUCATIONAL_ONLY"
STATUS_UNAVAILABLE = "UNAVAILABLE"
VALID_STATUSES = {STATUS_TRAINED, STATUS_READY, STATUS_EDUCATIONAL, STATUS_UNAVAILABLE}


@dataclass
class Task:
    task_id: str
    display_name: str
    cancer_context: str
    modality: str
    task_type: str
    declared_status: str
    labels: dict[int, str]
    source: dict[str, Any]
    label_semantics: str = ""
    split_provenance: str = ""
    known_limitations: list[str] = field(default_factory=list)
    blocked_reason: str = ""
    image_size: int = 28
    num_classes: int = 0

    @property
    def artifact_dir(self) -> Path:
        return ARTIFACT_ROOT / self.task_id

    @property
    def checkpoint_path(self) -> Path:
        return self.artifact_dir / "model.pt"

    @property
    def metrics_path(self) -> Path:
        return REPORT_ROOT / self.task_id / "metrics.json"

    @property
    def class_names(self) -> list[str]:
        return [self.labels[i] for i in sorted(self.labels)]

    def has_artifact(self) -> bool:
        """True only if a checkpoint AND its metrics are both on disk.

        Status is derived from the filesystem, never from the YAML's hopes. A task
        cannot claim to be trained because someone edited a config file.
        """
        return self.checkpoint_path.is_file() and self.metrics_path.is_file()

    def effective_status(self) -> str:
        if self.has_artifact():
            return STATUS_TRAINED
        if self.declared_status == STATUS_TRAINED:
            # YAML says trained but no artifact exists - trust the disk.
            return STATUS_READY
        return self.declared_status

    def load_metrics(self) -> dict[str, Any] | None:
        if not self.metrics_path.is_file():
            return None
        return json.loads(self.metrics_path.read_text(encoding="utf-8"))

    def to_public_dict(self) -> dict[str, Any]:
        """What the API and frontend are allowed to see."""
        return {
            "task_id": self.task_id,
            "display_name": self.display_name,
            "cancer_context": self.cancer_context,
            "modality": self.modality,
            "task_type": self.task_type,
            "status": self.effective_status(),
            "blocked_reason": self.blocked_reason or None,
            "num_classes": self.num_classes or len(self.labels),
            "labels": self.class_names,
            "label_semantics": self.label_semantics,
            "split_provenance": self.split_provenance,
            "known_limitations": self.known_limitations,
            "source": {
                "provider": self.source.get("provider"),
                "key": self.source.get("key"),
                "license": self.source.get("license"),
                "homepage": self.source.get("homepage"),
                "paper": self.source.get("paper"),
                "upstream_paper": self.source.get("upstream_paper"),
                "requires_account": self.source.get("requires_account", False),
            },
        }


class Registry:
    def __init__(self, path: Path | None = None) -> None:
        self.path = path or REGISTRY_PATH
        raw = yaml.safe_load(self.path.read_text(encoding="utf-8"))
        self.contexts: dict[str, Any] = raw.get("cancer_contexts", {})
        self.tasks: dict[str, Task] = {}
        for task_id, cfg in raw.get("tasks", {}).items():
            status = cfg["status"]
            if status not in VALID_STATUSES:
                raise ValueError(f"{task_id}: unknown status {status!r}")

            # An unquoted "label: value" inside a YAML list parses as a dict, not a
            # string. That reached the frontend once and crashed React with
            # "Objects are not valid as a React child". Catch it at load time, where
            # the error can name the offending entry.
            limits = cfg.get("known_limitations", [])
            for i, item in enumerate(limits):
                if not isinstance(item, str):
                    raise ValueError(
                        f"{task_id}: known_limitations[{i}] parsed as {type(item).__name__}, "
                        f"not a string: {item!r}. A colon followed by a space makes YAML "
                        f"read the entry as a mapping - wrap it in quotes.")
            self.tasks[task_id] = Task(
                task_id=task_id,
                display_name=cfg["display_name"],
                cancer_context=cfg["cancer_context"],
                modality=cfg["modality"],
                task_type=cfg["task_type"],
                declared_status=status,
                labels={int(k): v for k, v in cfg.get("labels", {}).items()},
                source=cfg.get("source", {}),
                label_semantics=cfg.get("label_semantics", "").strip(),
                split_provenance=cfg.get("split_provenance", "").strip(),
                known_limitations=list(cfg.get("known_limitations", [])),
                blocked_reason=cfg.get("blocked_reason", "").strip(),
                image_size=int(cfg.get("image_size", 28)),
                num_classes=int(cfg.get("num_classes", 0)),
            )

    def __getitem__(self, task_id: str) -> Task:
        if task_id not in self.tasks:
            raise KeyError(f"unknown task {task_id!r}; known: {sorted(self.tasks)}")
        return self.tasks[task_id]

    def get(self, task_id: str) -> Task | None:
        return self.tasks.get(task_id)

    def medmnist_tasks(self) -> list[Task]:
        return [t for t in self.tasks.values() if t.source.get("provider") == "medmnist"]

    def trained_tasks(self) -> list[Task]:
        return [t for t in self.tasks.values() if t.effective_status() == STATUS_TRAINED]

    def context_summary(self) -> list[dict[str, Any]]:
        """One row per abstract-required cancer context, with its true status.

        All six contexts always appear. A context with no trained model says so.
        """
        out = []
        for key, cfg in self.contexts.items():
            task = self.get(cfg.get("primary_task", ""))
            out.append({
                "context": key,
                "label": cfg.get("label", key.title()),
                "primary_task": cfg.get("primary_task"),
                "status": task.effective_status() if task else STATUS_UNAVAILABLE,
                "modality": task.modality if task else None,
                "blocked_reason": (task.blocked_reason or None) if task else None,
            })
        return out


_cached: Registry | None = None


def load_registry(refresh: bool = False) -> Registry:
    global _cached
    if _cached is None or refresh:
        _cached = Registry()
    return _cached
