"""Tests for the registry, audit and prediction guards.

These are the checks that protect the project's central promise: that a status,
a label, or a metric shown anywhere is the truth. They run without any trained
model present, so they work on a fresh clone.
"""
import json
import numpy as np
import pytest

from ml.data.audit import audit_task, cross_split_overlap, dhash, _popcount64
from ml.registry import STATUS_TRAINED, STATUS_UNAVAILABLE, load_registry


def test_registry_loads_and_every_task_is_well_formed():
    reg = load_registry(refresh=True)
    assert reg.tasks, "registry is empty"
    for task in reg.tasks.values():
        assert task.labels, f"{task.task_id} declares no labels"
        assert sorted(task.labels) == list(range(len(task.labels))), \
            f"{task.task_id} label indices must be contiguous from 0"
        if task.num_classes:
            assert task.num_classes == len(task.labels), \
                f"{task.task_id} num_classes disagrees with its label count"
        assert task.label_semantics, \
            f"{task.task_id} has no label_semantics; every task must say what its labels mean"
        if task.effective_status() == STATUS_UNAVAILABLE:
            assert task.blocked_reason, f"{task.task_id} is UNAVAILABLE without a reason"


def test_all_six_abstract_contexts_are_present():
    reg = load_registry(refresh=True)
    assert set(reg.contexts) == {"blood", "lung", "skin", "brain", "liver", "bone"}
    for row in reg.context_summary():
        assert row["status"], f"{row['context']} has no status"


def test_status_comes_from_disk_not_from_yaml():
    """A task cannot claim to be trained just because the config says so."""
    reg = load_registry(refresh=True)
    for task in reg.tasks.values():
        if task.effective_status() == STATUS_TRAINED:
            assert task.has_artifact(), \
                f"{task.task_id} reports TRAINED but has no checkpoint+metrics on disk"


def test_unavailable_tasks_refuse_to_train():
    from ml.train import train_task
    reg = load_registry(refresh=True)
    blocked = [t for t in reg.tasks.values() if t.effective_status() == STATUS_UNAVAILABLE]
    assert blocked, "expected at least one blocked task in this environment"
    with pytest.raises(SystemExit, match="REFUSING"):
        train_task(blocked[0], "small_cnn", 1, 1e-3, 32, 0, False, 1)


# ---------------------------------------------------------------- audit ---

def test_popcount_matches_reference():
    rng = np.random.default_rng(7)
    x = rng.integers(0, 2**63, size=2000, dtype=np.uint64)
    expected = np.array([bin(int(v)).count("1") for v in x])
    assert (_popcount64(x) == expected).all()
    assert _popcount64(np.array([0, 1, 3, 255], dtype=np.uint64)).tolist() == [0, 1, 2, 8]


def test_identical_images_hash_identically():
    img = np.random.default_rng(1).integers(0, 255, (8, 20, 20, 3), dtype=np.uint8)
    h = dhash(img)
    assert (dhash(img.copy()) == h).all()


def test_cross_split_overlap_detects_a_planted_duplicate():
    rng = np.random.default_rng(3)
    train = rng.integers(0, 255, (40, 20, 20, 3), dtype=np.uint8)
    test = rng.integers(0, 255, (10, 20, 20, 3), dtype=np.uint8)
    test[0] = train[5]                       # plant one exact duplicate
    res = cross_split_overlap(dhash(train), dhash(test))
    assert res["exact_matches"] >= 1, "an exact duplicate went undetected"
    assert res["compared"] == 10


def test_audit_reports_imbalance_and_leakage_as_warnings():
    rng = np.random.default_rng(5)
    reg = load_registry(refresh=True)
    task = reg["blood_cell_bloodmnist"]
    n = len(task.labels)
    # a deliberately lopsided split: class 0 appears 30x, the rest once each
    labels = np.array([0] * 30 + list(range(1, n)), dtype=np.int64)
    imgs = rng.integers(0, 255, (len(labels), 16, 16, 3), dtype=np.uint8)
    test_imgs = imgs[:5].copy()              # all five are duplicates of train
    report = audit_task(task, {"train": (imgs, labels),
                               "test": (test_imgs, labels[:5])})
    assert report["leakage"]["train_vs_test"]["exact_matches"] == 5
    assert any("duplicate" in w for w in report["warnings"])
    assert any("imbalance" in w for w in report["warnings"])


def test_every_string_field_is_actually_a_string():
    """Guards a real bug: an unquoted 'label: value' in a YAML list becomes a dict.

    Two entries did exactly that and crashed the React console with
    "Objects are not valid as a React child".
    """
    reg = load_registry(refresh=True)
    for task in reg.tasks.values():
        for i, item in enumerate(task.known_limitations):
            assert isinstance(item, str), \
                f"{task.task_id}: known_limitations[{i}] is {type(item).__name__}: {item!r}"
        assert isinstance(task.label_semantics, str)
        assert isinstance(task.split_provenance, str)
        for idx, name in task.labels.items():
            assert isinstance(name, str), f"{task.task_id}: label {idx} is not a string"


def test_registry_rejects_a_dict_in_known_limitations(tmp_path):
    """The loader must fail loudly rather than let a dict reach the frontend."""
    import yaml
    from ml.registry import REGISTRY_PATH, Registry
    raw = yaml.safe_load(REGISTRY_PATH.read_text(encoding="utf-8"))
    first = next(iter(raw["tasks"]))
    raw["tasks"][first]["known_limitations"] = [{"bad entry": "parsed as a mapping"}]
    bad = tmp_path / "registry.yaml"
    bad.write_text(yaml.safe_dump(raw), encoding="utf-8")
    with pytest.raises(ValueError, match="not a string"):
        Registry(bad)
